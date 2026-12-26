from __future__ import annotations

import json
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT, settings
from app.database import get_db
from app.models import AuditLog, EvalRun, User
from app.routers.auth import get_current_user
from app.schemas import EvalTokenRequest, EvalTokenResponse
from app.security import hash_password, issue_bearer_token, new_id, rate_limiter
from app.services.allergens import normalize_allergen_list, normalize_diet
from app.services.eta import CITY_CENTROIDS

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.post("/token", response_model=EvalTokenResponse)
def create_eval_token(payload: EvalTokenRequest, request: Request, db: Session = Depends(get_db)):
    """
    Competition automated evaluation endpoint (M1).
    Creates a fresh isolated eval user with the supplied profile and returns a usable bearer token
    valid for both the Commerce API and the remote MCP /mcp endpoint.
    """
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(f"eval_token:{ip}", settings.eval_token_rpm):
        raise HTTPException(status_code=429, detail={"code": "RATE_LIMITED", "message": "Rate limit exceeded."})

    uid = new_id()
    city = payload.city.strip() or "Pune"
    coords = CITY_CENTROIDS.get(city.lower())
    allergens = normalize_allergen_list(payload.allergens)
    diet = normalize_diet(payload.diet)
    address = payload.address.strip() if payload.address else f"Central Area, {city}"

    user = User(
        id=uid,
        email=f"eval-{uid[:12]}@eval.twiggygenie.local",
        name=f"Eval User ({diet})",
        password_hash=hash_password(secrets.token_urlsafe(24)),
        role="eval",
        is_eval=True,
        diet=diet,
        allergens=allergens,
        city=city,
        address=address,
        lat=coords[0] if coords else None,
        lng=coords[1] if coords else None,
        budget=payload.budget,
        spice_preference=3,
        preferred_cuisines=[],
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, expires_at = issue_bearer_token(db, user, label="eval-token", ttl_hours=settings.eval_token_ttl_hours)
    return EvalTokenResponse(
        token=token,
        user_id=user.id,
        expires_at=expires_at,
        profile={
            "diet": user.diet,
            "allergens": user.allergens,
            "city": user.city,
            "budget": user.budget,
            "address": user.address,
        },
    )


@router.get("/results")
def get_eval_results(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return latest evaluation run summary and current user's own audit logs (never exposes other users)."""
    latest = db.query(EvalRun).order_by(EvalRun.created_at.desc()).first()
    file_report = None
    report_path = PROJECT_ROOT / "backend" / "evals" / "latest_eval_results.json"
    if report_path.exists():
        try:
            file_report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception:
            file_report = None

    security_report = None
    sec_path = PROJECT_ROOT / "backend" / "evals" / "latest_security_results.json"
    if sec_path.exists():
        try:
            security_report = json.loads(sec_path.read_text(encoding="utf-8"))
        except Exception:
            security_report = None

    my_logs = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(30)
        .all()
    )

    return {
        "latest_run": (
            {
                "id": latest.id,
                "run_type": latest.run_type,
                "summary": latest.summary_json,
                "results": latest.results_json,
                "created_at": latest.created_at.isoformat(),
            }
            if latest
            else file_report
        ),
        "security_results": security_report,
        "my_audit_logs": [
            {
                "id": log.id,
                "channel": log.channel,
                "action": log.action,
                "status": log.status,
                "detail": log.detail,
                "created_at": log.created_at.isoformat(),
            }
            for log in my_logs
        ],
    }
