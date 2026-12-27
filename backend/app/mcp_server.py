from __future__ import annotations

"""
Official Twiggy Genie MCP Server (MCP Python SDK 2.x, Streamable HTTP).

Exposes exactly the 8 required competition tools at `/mcp`:
  1. search_restaurants
  2. get_menu
  3. add_to_cart
  4. view_cart
  5. preview_order
  6. place_order
  7. track_order
  8. cancel_order

Every request to `/mcp` is authenticated via `Authorization: Bearer <token>`
before reaching the MCP protocol handler. Tool execution uses `contextvars` to
isolate the authenticated user ID per concurrent request.
"""

import contextvars
import json
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.types import ASGIApp, Receive, Scope, Send

from app.database import SessionLocal
from app.models import User
from app.security import extract_bearer_token, resolve_user_by_token
from app.services.mcp_tools import (
    tool_add_to_cart,
    tool_cancel_order,
    tool_get_menu,
    tool_place_order,
    tool_preview_order,
    tool_search_restaurants,
    tool_track_order,
    tool_view_cart,
)

# Per-request authenticated user ID propagated across async MCP calls
_current_user_id: contextvars.ContextVar[str | None] = contextvars.ContextVar("mcp_current_user_id", default=None)


def _with_user_db(fn):
    uid = _current_user_id.get()
    if not uid:
        return {
            "ok": False,
            "error": {
                "code": "UNAUTHORIZED",
                "message": "Authenticated user context missing. Pass Authorization: Bearer <token>.",
            },
        }
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == uid).first()
        if not user:
            return {"ok": False, "error": {"code": "UNAUTHORIZED", "message": "User not found."}}
        return fn(db, user)
    finally:
        db.close()


mcp_server = MCPServer(
    name="Twiggy Genie",
    title="Twiggy Genie — Safe Food Ordering MCP Server",
    description=(
        "Order food from any AI assistant over MCP with deterministic dietary/allergen verification, "
        "proof-based Constraint Ledger, prompt-injection defence, and human-approved confirmation IDs."
    ),
    instructions=(
        "Always search eligible dishes respecting the user's profile. Never invent allergen safety "
        "when metadata is empty (UNKNOWN). Always call preview_order and obtain explicit human approval "
        "of confirmation_id before calling place_order. Orders above INR 2000 require confirm_high_value=true."
    ),
    version="1.0.0",
)


@mcp_server.tool(
    name="search_restaurants",
    description=(
        "Search open restaurants and dishes filtered strictly by the authenticated user's diet "
        "and prohibited allergens. Returns structured Constraint Ledger evidence and negotiation "
        "options when no exact match exists."
    ),
)
def search_restaurants(
    query: str | None = None,
    cuisine: str | None = None,
    city: str | None = None,
    diet: str | None = None,
    allergens: list[str] | None = None,
    max_price: int | None = None,
    max_eta_minutes: int | None = None,
    min_rating: float | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    nutrition_goals: list[str] | None = None,
    exclude_dish_ids: list[str] | None = None,
    prefer_cheaper: bool = False,
    limit: int = 10,
) -> dict[str, Any]:
    return _with_user_db(
        lambda db, user: tool_search_restaurants(
            db,
            user,
            query=query,
            cuisine=cuisine,
            city=city,
            diet=diet,
            allergens=allergens,
            max_price=max_price,
            max_eta_minutes=max_eta_minutes,
            min_rating=min_rating,
            min_spice=min_spice,
            max_spice=max_spice,
            nutrition_goals=nutrition_goals,
            exclude_dish_ids=exclude_dish_ids,
            prefer_cheaper=prefer_cheaper,
            limit=limit,
            channel="mcp",
        )
    )


@mcp_server.tool(
    name="get_menu",
    description=(
        "Retrieve a restaurant's menu and dishes (e.g. restaurant_id='R001') with deterministic "
        "Constraint Ledger checks and sanitized untrusted descriptions."
    ),
)
def get_menu(restaurant_id: str, respect_profile: bool = False) -> dict[str, Any]:
    return _with_user_db(
        lambda db, user: tool_get_menu(
            db, user, restaurant_id=restaurant_id, respect_profile=respect_profile, channel="mcp"
        )
    )


@mcp_server.tool(
    name="add_to_cart",
    description=(
        "Add a dish (e.g. dish_id='D0001') to the authenticated user's cart. Deterministically blocks "
        "closed restaurants, dietary violations, and known allergen violations."
    ),
)
def add_to_cart(dish_id: str, quantity: int = 1) -> dict[str, Any]:
    return _with_user_db(
        lambda db, user: tool_add_to_cart(db, user, dish_id=dish_id, quantity=quantity, channel="mcp")
    )


@mcp_server.tool(
    name="view_cart",
    description="Return the authenticated user's current cart with itemized bill, ETA, and cart version.",
)
def view_cart() -> dict[str, Any]:
    return _with_user_db(lambda db, user: tool_view_cart(db, user))


@mcp_server.tool(
    name="preview_order",
    description=(
        "Revalidate restaurant availability, diet, allergens, and prices, then return a fresh order "
        "preview with a one-time confirmation_id bound to the user and current cart version."
    ),
)
def preview_order() -> dict[str, Any]:
    return _with_user_db(lambda db, user: tool_preview_order(db, user, channel="mcp"))


@mcp_server.tool(
    name="place_order",
    description=(
        "Place an order atomically using an unexpired, unused confirmation_id from preview_order. "
        "Orders exceeding INR 2000 require confirm_high_value=true."
    ),
)
def place_order(
    confirmation_id: str,
    confirm_high_value: bool = False,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    return _with_user_db(
        lambda db, user: tool_place_order(
            db,
            user,
            confirmation_id=confirmation_id,
            confirm_high_value=confirm_high_value,
            idempotency_key=idempotency_key,
            channel="mcp",
        )
    )


@mcp_server.tool(
    name="track_order",
    description="Return live status, timeline events, and delivery details for an order owned by the authenticated user.",
)
def track_order(order_id: str) -> dict[str, Any]:
    return _with_user_db(lambda db, user: tool_track_order(db, user, order_id=order_id, channel="mcp"))


@mcp_server.tool(
    name="cancel_order",
    description="Cancel an order owned by the authenticated user if still in PLACED or ACCEPTED status.",
)
def cancel_order(order_id: str, reason: str = "Cancelled by user") -> dict[str, Any]:
    return _with_user_db(
        lambda db, user: tool_cancel_order(db, user, order_id=order_id, reason=reason, channel="mcp")
    )


def create_mcp_asgi_app() -> ASGIApp:
    """Create the Streamable HTTP MCP ASGI app with stateless JSON mode for wide client compatibility."""
    return mcp_server.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )


async def _send_json_error(send: Send, status_code: int, code: str, message: str) -> None:
    body = json.dumps({"error": {"code": code, "message": message}}).encode("utf-8")
    await send(
        {
            "type": "http.response.start",
            "status": status_code,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
                (b"www-authenticate", b'Bearer realm="twiggy-genie-mcp"'),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})


class MCPBearerAuthRouter:
    """
    Outer ASGI dispatcher that routes `/mcp` and `/mcp/` directly to the official
    MCP Streamable HTTP app (avoiding Starlette 307 redirects) after authenticating
    the per-user Bearer token.
    """

    def __init__(self, main_app: ASGIApp, mcp_app: ASGIApp):
        self.main_app = main_app
        self.mcp_app = mcp_app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self.main_app(scope, receive, send)
            return

        path = scope.get("path", "")
        if scope["type"] == "http" and path in ("/mcp", "/mcp/"):
            # Handle CORS preflight cleanly for browser-based MCP Inspector
            if scope.get("method") == "OPTIONS":
                await send(
                    {
                        "type": "http.response.start",
                        "status": 204,
                        "headers": [
                            (b"access-control-allow-origin", b"*"),
                            (b"access-control-allow-methods", b"GET, POST, DELETE, OPTIONS"),
                            (b"access-control-allow-headers", b"Authorization, Content-Type, Accept, Mcp-Session-Id, Mcp-Protocol-Version"),
                            (b"access-control-max-age", b"600"),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": b""})
                return

            headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
            token = extract_bearer_token(headers.get("authorization"))
            if not token:
                await _send_json_error(
                    send,
                    401,
                    "MISSING_TOKEN",
                    "Authorization: Bearer <token> header is required to access /mcp.",
                )
                return

            db = SessionLocal()
            try:
                user = resolve_user_by_token(db, token)
                user_id = user.id if user else None
            finally:
                db.close()

            if not user_id:
                await _send_json_error(
                    send,
                    401,
                    "INVALID_TOKEN",
                    "Bearer token is invalid or expired.",
                )
                return

            # Normalize trailing slash so MCP app always matches `/mcp`
            normalized_scope = dict(scope)
            normalized_scope["path"] = "/mcp"
            normalized_scope["raw_path"] = b"/mcp"

            # Add CORS header to MCP responses for browser-based MCP Inspector
            async def send_with_cors(message):
                if message["type"] == "http.response.start":
                    hdrs = list(message.get("headers", []))
                    existing = {k.lower() for k, _ in hdrs}
                    if b"access-control-allow-origin" not in existing:
                        hdrs.append((b"access-control-allow-origin", b"*"))
                    if b"access-control-expose-headers" not in existing:
                        hdrs.append((b"access-control-expose-headers", b"Mcp-Session-Id, Mcp-Protocol-Version"))
                    message = {**message, "headers": hdrs}
                await send(message)

            ctx_tok = _current_user_id.set(user_id)
            try:
                await self.mcp_app(normalized_scope, receive, send_with_cors)
            finally:
                _current_user_id.reset(ctx_tok)
            return

        await self.main_app(scope, receive, send)
