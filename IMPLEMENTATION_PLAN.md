# Twiggy Genie — Implementation Plan

**Competition:** India AI Open | Round 2 | AI Engineer  
**Tagline:** "Discover smarter. Order safer. Stay in control."

## Architecture Overview

Monorepo layout at `twiggy-genie/`:

```text
twiggy-genie/
├── data/
│   └── raw/twiggy_genie_v1/      # Original competition archive (read-only source of truth)
├── backend/
│   ├── app/
│   │   ├── config.py             # Pydantic settings (env vars, JWT, DB, Gemini, CORS)
│   │   ├── database.py           # SQLAlchemy engine/session (SQLite dev, PostgreSQL prod)
│   │   ├── models.py             # ORM models: User, AuthToken, Restaurant, Dish, Cart, CartItem, Confirmation, Order, OrderEvent, Conversation, Message, AuditLog, EvalRun
│   │   ├── schemas.py            # Typed Pydantic v2 schemas for API + Constraint Ledger
│   │   ├── security.py           # Argon2/PBKDF2 password hashing, opaque+JWT bearer tokens, rate limiter
│   │   ├── seed.py               # Repeatable idempotent dataset importer (120 R, 3000 D)
│   │   ├── services/
│   │   │   ├── allergens.py      # Normalization + safety checks (FAILED / VERIFIED / UNKNOWN)
│   │   │   ├── eta.py            # Haversine ETA calculation + city centroids
│   │   │   ├── constraints.py    # Proof-Based Constraint Ledger + deterministic ranking + negotiation
│   │   │   ├── injection.py      # Untrusted data sanitizer & injection detector
│   │   │   ├── commerce.py       # All core commerce operations (shared by REST + MCP)
│   │   │   ├── orders.py         # Transaction state machine + background order lifecycle simulator
│   │   │   └── agent.py          # Genie AI Agent (Gemini tool-calling + deterministic fallback intent engine + MCP bridge)
│   │   ├── mcp_server.py         # Official MCP Python SDK Streamable HTTP server mounted at /mcp
│   │   ├── routers/
│   │   │   ├── auth.py           # /api/auth/signup, /login, /me, /logout
│   │   │   ├── eval_api.py       # /api/eval/token, /api/eval/results, /api/eval/run
│   │   │   ├── commerce.py       # /api/restaurants, /api/dishes, /api/cart, /api/orders
│   │   │   └── chat.py           # /api/chat/stream (SSE), /api/conversations
│   │   └── main.py               # FastAPI app, lifespan (migrations/seed/simulator), CORS, /health, /mcp mount
│   ├── alembic/                  # Alembic migrations
│   ├── tests/                    # Unit, integration, MCP, and 20-case security suite
│   ├── evals/                    # End-to-end 40-intent evaluation runner
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/           # Design system, Layout, Navbar, Chat, ConstraintLedger, CartPanel, ToolTrace, ConfirmModal, OrderTimeline
│   │   ├── pages/                # Landing, Auth, Workspace, Orders, Profile, EvalDashboard
│   │   ├── lib/api.ts            # Typed API client + SSE streaming consumer
│   │   ├── lib/auth.tsx          # Auth context + token persistence
│   │   └── types.ts              # Shared TypeScript interfaces
│   ├── vercel.json
│   └── package.json
├── render.yaml                   # Render blueprint (FastAPI + MCP + PostgreSQL)
├── DATASET_INTEGRITY_REPORT.md
├── IMPLEMENTATION_PLAN.md
├── REQUIREMENTS_TRACEABILITY.md
├── ARCHITECTURE.md
├── WALKTHROUGH_NOTES.md
└── README.md
```

## Key Engineering Decisions

1. **Single Commerce Service Layer**: Both FastAPI REST endpoints and the 8 MCP tools call `app/services/commerce.py`. The Genie AI Agent calls the **exact same 8 MCP tool functions** (via the internal MCP protocol handler / tool registry backed by identical schemas and auth context) so there is zero hidden ordering path.
2. **Official MCP Python SDK (`mcp` / `FastMCP`)**: Mounted on FastAPI at `/mcp` using Streamable HTTP transport (`stateless_http=True`, `json_response=True`) with per-request ASGI bearer-token auth middleware so external MCP clients (MCP Inspector, Claude Desktop, curl/Python `mcp` client) work reliably against `/mcp`.
3. **Database Portability**: SQLAlchemy 2.0 ORM + Alembic migrations targeting PostgreSQL (`DATABASE_URL=postgresql://...`) in production and SQLite (`sqlite:///./twiggy_genie.db`) for zero-friction local dev and automated tests.
4. **Transaction State Machine**: `confirmation_id` is cryptographically random, stored in DB bound to `(user_id, cart_version, cart_hash, total_amount, expires_at, used_at, requires_high_value_ack)`. Any cart mutation bumps `cart_version` and invalidates pending confirmations. `place_order` executes atomically inside a DB transaction, enforcing one-time use + idempotency key.
5. **High-Value Guardrail (> ₹2,000)**: `preview_order` sets `requires_high_value_confirmation: true` when `total > 2000`. `place_order` requires `confirm_high_value: true` (explicit second confirmation) for totals above ₹2,000.
6. **Honest Allergen Handling**:
   - Known allergen present → `FAILED` (hard-blocked in `add_to_cart` and excluded from eligible recommendations).
   - Empty `allergens: []` in dataset → `UNKNOWN` (flagged explicitly as "no allergen tags declared — not verified safe" with evidence note).
   - Non-empty `allergens` without the user's allergen → `VERIFIED` (absent from declared allergens).
7. **LLM Integration + Transparency**: Supports Google Gemini (`GEMINI_API_KEY`) via REST/SDK tool calling server-side. When `GEMINI_API_KEY` is not configured, the `/api/chat/stream` endpoint explicitly reports `agent_mode: "deterministic_nlu"` (honest labeling — never pretends an LLM ran!) while still executing the real MCP tools end-to-end.
8. **Order Simulator**: Reliable asyncio background loop inside FastAPI lifespan that transitions active orders: `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` on short configurable intervals (default 15s per step), plus an optional manual advance endpoint restricted to dev/testing.

## Phases & Milestones

- **Phase 1**: Backend foundation (`config`, `database`, `models`, `security`, `seed`, Alembic)
- **Phase 2**: Core services (`allergens`, `eta`, `injection`, `constraints`, `commerce`, `orders`)
- **Phase 3**: REST routers (`/api/auth`, `/api/eval/token`, `/api/restaurants`, `/api/cart`, `/api/orders`)
- **Phase 4**: Official MCP server at `/mcp` (8 tools, Streamable HTTP, bearer auth)
- **Phase 5**: Genie AI Agent (Gemini tool-calling + honest deterministic fallback + SSE `/api/chat/stream`)
- **Phase 6**: Polished React + Vite + Tailwind + shadcn-style UI (Landing, Auth, Workspace, Orders, Profile, EvalDashboard)
- **Phase 7**: Comprehensive test suite (unit, integration, MCP client, 20 security traps, 40-intent eval runner)
- **Phase 8**: Browser QA, deployment configs (`Dockerfile`, `render.yaml`, `vercel.json`), documentation (`README.md`, `ARCHITECTURE.md`, `WALKTHROUGH_NOTES.md`)
