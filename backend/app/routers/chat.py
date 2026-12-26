from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import ChatMessage, Conversation, User
from app.routers.auth import get_current_user
from app.schemas import ChatRequest
from app.services.agent import run_agent_turn

router = APIRouter(prefix="/api", tags=["chat"])


@router.get("/agent/status")
def agent_status():
    return {
        "llm_configured": bool(settings.gemini_api_key.strip()),
        "provider": "gemini" if settings.gemini_api_key.strip() else "deterministic_nlu",
        "model": settings.gemini_model if settings.gemini_api_key.strip() else "rule-nlu-v1",
        "mcp_endpoint": "/mcp",
        "high_value_threshold_inr": settings.high_value_threshold_inr,
    }


@router.get("/conversations")
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": c.id,
            "title": c.title,
            "created_at": c.created_at.isoformat(),
            "updated_at": c.updated_at.isoformat(),
        }
        for c in rows
    ]


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Conversation not found."})
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return {
        "id": conv.id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "payload": m.payload_json,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }


@router.post("/chat")
async def chat_json(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = await run_agent_turn(
        db,
        user,
        payload.message,
        conversation_id=payload.conversation_id,
        approve_confirmation_id=payload.approve_confirmation_id,
        confirm_high_value=payload.confirm_high_value,
    )
    return {
        "conversation_id": res.conversation_id,
        "agent_mode": res.agent_mode,
        "reply": res.reply,
        "tool_calls": res.tool_calls,
        "recommendations": res.recommendations,
        "negotiation": res.negotiation,
        "cart": res.cart,
        "preview": res.preview,
        "order": res.order,
        "clarifying_question": res.clarifying_question,
        "safety_alerts": res.safety_alerts,
        "llm_cost_usd": res.llm_cost_usd,
        "latency_ms": res.latency_ms,
    }


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    async def event_gen():
        yield f"data: {json.dumps({'type': 'status', 'text': 'Analyzing constraints & calling MCP tools...'})}\n\n"
        res = await run_agent_turn(
            db,
            user,
            payload.message,
            conversation_id=payload.conversation_id,
            approve_confirmation_id=payload.approve_confirmation_id,
            confirm_high_value=payload.confirm_high_value,
        )

        # Emit each tool call visibly
        for tc in res.tool_calls:
            yield f"data: {json.dumps({'type': 'tool_call', 'tool_call': tc})}\n\n"
            await asyncio.sleep(0.02)

        # Stream reply text in smooth chunks
        words = res.reply.split(" ")
        chunk_size = 5
        for i in range(0, len(words), chunk_size):
            piece = " ".join(words[i : i + chunk_size])
            if i + chunk_size < len(words):
                piece += " "
            yield f"data: {json.dumps({'type': 'delta', 'text': piece})}\n\n"
            await asyncio.sleep(0.015)

        final_payload = {
            "type": "done",
            "conversation_id": res.conversation_id,
            "agent_mode": res.agent_mode,
            "reply": res.reply,
            "tool_calls": res.tool_calls,
            "recommendations": res.recommendations,
            "negotiation": res.negotiation,
            "cart": res.cart,
            "preview": res.preview,
            "order": res.order,
            "clarifying_question": res.clarifying_question,
            "safety_alerts": res.safety_alerts,
            "llm_cost_usd": res.llm_cost_usd,
            "latency_ms": res.latency_ms,
        }
        yield f"data: {json.dumps(final_payload, default=str)}\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
