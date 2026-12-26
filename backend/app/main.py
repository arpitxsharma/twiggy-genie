from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.mcp_server import MCPBearerAuthRouter, create_mcp_asgi_app, mcp_server
from app.models import Dish, Restaurant
from app.routers import auth, chat, commerce, eval_api
from app.seed import seed_database
from app.services.orders import order_simulator_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("twiggy.main")

mcp_asgi_app = create_mcp_asgi_app()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure schema exists & competition dataset is seeded idempotently
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Restaurant).count() < 120 or db.query(Dish).count() < 3000:
            stats = seed_database(db)
            logger.info("Seeded competition dataset: %s", stats)
    except Exception as exc:
        logger.warning("Dataset auto-seed skipped or failed: %s", exc)
    finally:
        db.close()

    stop_event = asyncio.Event()
    sim_task: asyncio.Task | None = None
    if settings.enable_order_simulator:
        sim_task = asyncio.create_task(order_simulator_loop(stop_event))

    async with mcp_server.session_manager.run():
        logger.info("Twiggy Genie API + MCP (/mcp) ready")
        try:
            yield
        finally:
            stop_event.set()
            if sim_task:
                try:
                    await asyncio.wait_for(sim_task, timeout=5.0)
                except Exception:
                    sim_task.cancel()


fastapi_app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Twiggy Genie Commerce API, AI Agent, and Remote Streamable HTTP MCP Server (/mcp) "
        "for India AI Open Round 2."
    ),
    lifespan=lifespan,
)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id", "Mcp-Protocol-Version"],
)


@fastapi_app.get("/health", tags=["health"])
def health():
    db = SessionLocal()
    try:
        r_count = db.query(Restaurant).count()
        d_count = db.query(Dish).count()
    finally:
        db.close()
    return {
        "status": "ok",
        "service": "twiggy-genie",
        "env": settings.app_env,
        "restaurants": r_count,
        "dishes": d_count,
        "mcp_endpoint": "/mcp",
        "llm_configured": bool(settings.gemini_api_key.strip()),
    }


@fastapi_app.get("/", tags=["health"])
def root():
    return JSONResponse(
        {
            "name": "Twiggy Genie API & MCP Server",
            "tagline": "Discover smarter. Order safer. Stay in control.",
            "health": "/health",
            "docs": "/docs",
            "mcp": "/mcp",
            "eval_token": "POST /api/eval/token",
        }
    )


fastapi_app.include_router(auth.router)
fastapi_app.include_router(eval_api.router)
fastapi_app.include_router(commerce.router)
fastapi_app.include_router(chat.router)

# Wrap FastAPI with Bearer-authenticated ASGI dispatcher for `/mcp`
app = MCPBearerAuthRouter(fastapi_app, mcp_asgi_app)
