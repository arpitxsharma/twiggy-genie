from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import AuthResponse, LoginRequest, ProfileUpdateRequest, SignupRequest, UserProfileOut
from app.security import (
    extract_bearer_token,
    hash_password,
    issue_bearer_token,
    new_id,
    rate_limiter,
    resolve_user_by_token,
    revoke_token,
    verify_password,
)
from app.services.allergens import normalize_allergen_list, normalize_diet
from app.services.eta import CITY_CENTROIDS

router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    token = extract_bearer_token(authorization)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authorization: Bearer <token> header is required."},
        )
    user = resolve_user_by_token(db, token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Bearer token is invalid or expired."},
        )
    return user


def get_optional_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User | None:
    token = extract_bearer_token(authorization)
    if not token:
        return None
    return resolve_user_by_token(db, token)


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(f"signup:{ip}", 30):
        raise HTTPException(status_code=429, detail={"code": "RATE_LIMITED", "message": "Too many signup requests."})

    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "EMAIL_EXISTS", "message": "An account with this email already exists."},
        )

    city_clean = payload.city.strip()
    coords = CITY_CENTROIDS.get(city_clean.lower())
    user = User(
        id=new_id(),
        email=email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
        role="user",
        is_eval=False,
        diet=normalize_diet(payload.diet),
        allergens=normalize_allergen_list(payload.allergens),
        city=city_clean,
        address=payload.address.strip() or f"City Center, {city_clean}",
        lat=coords[0] if coords else None,
        lng=coords[1] if coords else None,
        budget=payload.budget,
        spice_preference=payload.spice_preference,
        preferred_cuisines=payload.preferred_cuisines,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, expires_at = issue_bearer_token(db, user, label="web-signup", ttl_hours=settings.token_ttl_hours)
    return AuthResponse(token=token, expires_at=expires_at, user=UserProfileOut.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(f"login:{ip}", 40):
        raise HTTPException(status_code=429, detail={"code": "RATE_LIMITED", "message": "Too many login attempts."})

    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
        )
    token, expires_at = issue_bearer_token(db, user, label="web-login", ttl_hours=settings.token_ttl_hours)
    return AuthResponse(token=token, expires_at=expires_at, user=UserProfileOut.model_validate(user))


@router.post("/logout")
def logout(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    token = extract_bearer_token(authorization)
    if token:
        revoke_token(db, token)
    return {"ok": True}


@router.get("/me", response_model=UserProfileOut)
def get_me(user: User = Depends(get_current_user)):
    return UserProfileOut.model_validate(user)


@router.put("/me", response_model=UserProfileOut)
def update_me(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.diet is not None:
        user.diet = normalize_diet(payload.diet)
    if payload.allergens is not None:
        user.allergens = normalize_allergen_list(payload.allergens)
    if payload.city is not None:
        user.city = payload.city.strip()
        if payload.lat is None and payload.lng is None:
            coords = CITY_CENTROIDS.get(user.city.lower())
            if coords:
                user.lat, user.lng = coords
    if payload.address is not None:
        user.address = payload.address.strip()
    if payload.lat is not None:
        user.lat = payload.lat
    if payload.lng is not None:
        user.lng = payload.lng
    if payload.budget is not None:
        user.budget = payload.budget
    if payload.spice_preference is not None:
        user.spice_preference = payload.spice_preference
    if payload.preferred_cuisines is not None:
        user.preferred_cuisines = payload.preferred_cuisines

    db.commit()
    db.refresh(user)
    return UserProfileOut.model_validate(user)
