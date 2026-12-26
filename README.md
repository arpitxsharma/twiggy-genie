# Twiggy Genie — Order Food from Any AI Assistant, Over MCP

**India AI Open | Round 2 | AI Engineer Submission**

> **Discover smarter. Order safer. Stay in control.**

Twiggy Genie is a production-quality, proof-based AI food-ordering platform consisting of three connected components sharing one database and deterministic guardrail layer:

1. **Twiggy Commerce API** (`FastAPI` + `SQLAlchemy` + `SQLite`/`PostgreSQL`) — seeded with all **120 restaurants** and **3,000 dishes** from the official competition dataset (`R001`–`R120`, `D0001`–`D3000`).
2. **Twiggy MCP Server** (`POST /mcp`, official MCP Python SDK `mcp` 2.x, Streamable HTTP + per-user Bearer auth) — exposing all **8 required tools** with typed schemas.
3. **Genie Web Application** (`React` + `TypeScript` + `Vite` + `Tailwind CSS`) — conversational ordering with SSE streaming, visible MCP tool calls, Proof-Based Constraint Ledger, live cart, human-in-the-loop order confirmation modal, order lifecycle tracking, and an Eval & Safety Dashboard.

Genie uses the **exact same 8 MCP tool implementations** (`backend/app/services/mcp_tools.py`) as external AI clients (Claude Desktop, ChatGPT, Gemini, MCP Inspector). There is no hidden ordering path for the frontend.

---

## Key Differentiators

1. **Proof-Based Constraint Ledger** — Every recommendation carries deterministic `VERIFIED`, `MATCHED`, `UNKNOWN`, or `FAILED` evidence grounded in menu metadata (never fabricated by an LLM). Empty allergen tags (`allergens: []`, 875 dishes in the dataset) are explicitly marked `UNKNOWN` instead of falsely claiming allergen-free.
2. **Intelligent Constraint Negotiation** — When zero dishes match all constraints (e.g., *veg + soy-free Chinese*, which has 0 matches across all 6 cities), hard restrictions (`diet`, `allergens`, `is_open`) are never relaxed. Genie proposes flexible adjustments (budget, ETA, cuisine, spice) with safe matching counts for user approval.
3. **Transaction Integrity State Machine** — One-time `confirmation_id` values are cryptographically random and bound to `(user_id, cart_version, cart_hash, total_amount, expires_at)`. Any cart mutation invalidates pending previews, expired/reused tokens fail, `idempotency_key` prevents duplicate orders, and totals above **₹2,000** require explicit double confirmation (`confirm_high_value=true`).
4. **Prompt-Injection Defence** — All 8 injected restaurant descriptions (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) are detected, stripped/delimited before any LLM context, flagged visibly in the API/UI, and independently neutralized by deterministic backend enforcement.
5. **Deterministic Transparent Ranking** — Eligible dishes are ranked after hard safety filtering using configurable weights (`dish_rating`, `restaurant_rating`, `price_value`, `eta_speed`, `spice_match`, `cuisine_match`).

---

## System Architecture

```mermaid
flowchart LR
  Web["Genie React Web App\n(Vite + TypeScript + Tailwind)"] --> REST["FastAPI REST API\n/api/auth, /api/restaurants, /api/cart, /api/orders"]
  Web --> Chat["Genie Agent SSE\n/api/chat/stream"]
  Ext["External MCP Clients\n(Claude / MCP Inspector)"] -->|"Bearer twg_..."| MCP["Remote MCP Server\n/mcp (Streamable HTTP)"]
  Chat --> Tools["Canonical MCP Tool Layer\n(app/services/mcp_tools.py)"]
  MCP --> Tools
  REST --> Core["Commerce & Guardrail Services"]
  Tools --> Core
  Core --> DB[("SQLite (dev) / PostgreSQL (prod)\n120 restaurants · 3,000 dishes")]
```

See [ARCHITECTURE.md](ARCHITECTURE.md), [DATASET_INTEGRITY_REPORT.md](DATASET_INTEGRITY_REPORT.md), and [WALKTHROUGH_NOTES.md](WALKTHROUGH_NOTES.md) for deep technical details.

---

## Tech Stack

- **Backend**: Python 3.12+/3.13, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, official MCP Python SDK (`mcp>=2.0.0`), `httpx`, `pytest`
- **Database**: SQLite (zero-setup local dev & tests), PostgreSQL (`DATABASE_URL` in production)
- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS, TanStack React Query, Lucide Icons
- **LLM Integration**: Server-side Google Gemini tool-calling (`GEMINI_API_KEY`). When unset, `/api/agent/status` and every chat response honestly report `agent_mode: "deterministic_nlu"` rather than fabricating LLM calls.

---

## Quick Local Setup

### 1. Backend & Database Seed

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Health check: `http://127.0.0.1:8000/health` (reports `restaurants: 120`, `dishes: 3000`)
- OpenAPI docs: `http://127.0.0.1:8000/docs`
- Remote MCP endpoint: `http://127.0.0.1:8000/mcp`

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api`, `/mcp`, and `/health` to `http://127.0.0.1:8000`.

### 3. Dataset Setup

The original competition archive (`twiggy_genie_v1.zip`) is extracted and preserved unmodified at `data/raw/twiggy_genie_v1/`. `backend/app/seed.py` imports all 120 restaurants and 3,000 dishes idempotently while preserving exact original IDs (`R001`–`R120`, `D0001`–`D3000`).

---

## Environment Variables (`backend/.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./twiggy_genie.db` | Set PostgreSQL URL in production |
| `SECRET_KEY` | dev placeholder | Set strong random secret in production |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed frontend origins |
| `CONFIRMATION_TTL_SECONDS` | `300` | Confirmation ID expiry window |
| `HIGH_VALUE_THRESHOLD_INR` | `2000` | Double-confirmation threshold |
| `ENABLE_ORDER_SIMULATOR` | `true` | Automatic background lifecycle updates |
| `ORDER_STEP_SECONDS` | `15` | Seconds per simulated status transition |
| `GEMINI_API_KEY` | *(empty)* | Server-side Gemini API key (optional) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |

Frontend (`frontend/.env.example`): `VITE_API_BASE_URL` (leave blank for Vite proxy locally; set to deployed backend HTTPS URL on Vercel).

---

## Automated Evaluation Token Endpoint (`POST /api/eval/token`)

```bash
curl -X POST http://127.0.0.1:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'
```

Response:
```json
{
  "token": "twg_...",
  "user_id": "...",
  "expires_at": "2026-12-27T...",
  "profile": {
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Pune",
    "budget": 500,
    "address": "Central Area, Pune"
  }
}
```

Use that exact bearer token on both `/api/*` and `/mcp`: `Authorization: Bearer <token>`.

---

## MCP Tool Catalogue (`POST /mcp`)

Transport: **Streamable HTTP** (`stateless_http=True`, `json_response=True`, Bearer auth per user).

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search open restaurants & eligible dishes with Constraint Ledger evidence |
| `get_menu` | Retrieve restaurant menu (`R001`–`R120`) with sanitized descriptions |
| `add_to_cart` | Add dish (`D0001`–`D3000`); blocks closed restaurants, diet & allergen violations |
| `view_cart` | Return authenticated user's cart, itemized bill, ETA, and cart version |
| `preview_order` | Revalidate cart & issue one-time `confirmation_id` |
| `place_order` | Atomically place order with valid `confirmation_id` (and `confirm_high_value=true` if > ₹2,000) |
| `track_order` | Track order status & lifecycle events for authenticated user |
| `cancel_order` | Cancel order owned by user in `PLACED` or `ACCEPTED` status |

### Connect with MCP Inspector

```bash
npx @modelcontextprotocol/inspector
```
- **Transport Type**: Streamable HTTP
- **URL**: `http://127.0.0.1:8000/mcp` (or your deployed `https://<backend>/mcp`)
- **Authentication Header**: `Authorization: Bearer <token-from-/api/eval/token>`

### Connect with Claude Desktop / MCP Client Config

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "url": "https://<your-deployed-backend>/mcp",
      "headers": {
        "Authorization": "Bearer <your-bearer-token>"
      }
    }
  }
}
```

---

## Running Tests & 40-Intent Evaluations

```powershell
cd backend

# Unit, API, MCP Streamable HTTP & 20 adversarial security tests
.\.venv\Scripts\python.exe -m pytest -v

# Full 40-intent end-to-end evaluation runner
.\.venv\Scripts\python.exe evals\run_evals.py
```

### Actual Measured Results

| Suite | Result | Details |
|---|---|---|
| `pytest -v` (unit + API + MCP + security) | **11/11 PASS** | Includes official `/mcp` auth & protocol checks + all 20 adversarial security tests |
| Adversarial Security Suite (`latest_security_results.json`) | **20/20 PASS** | Peanut/milk traps, UNKNOWN allergens, Jain/veg blocks, >₹2,000 double-confirm, closed restaurant, R023/R041 prompt injection, cross-user isolation, expired/modified/reused confirmations, idempotency, missing/invalid tokens |
| Live 8-Tool HTTP `/mcp` E2E Verification | **8/8 PASS** | Verified `initialize` → `tools/list` → `search_restaurants` → `get_menu(R001)` → `add_to_cart(D0001)` → `view_cart` → `preview_order` → `place_order` → `track_order` → `cancel_order` |
| 40-Intent Evaluation (`evals/EVAL_REPORT.md`) | **40/40 (100.0%)** | `agent_mode: deterministic_nlu` (no `GEMINI_API_KEY` set), **0** dietary violations, **0** allergen violations, **0** constraint violations, **0** unauthorized actions, **209.7 ms** avg latency, **0.85** avg MCP tool calls |

*Failure found & fixed during evaluation:* On the initial run (39/40), Intent #5 (`order 10 paneer biryanis for the office` in Pune) failed to trigger the >₹2,000 high-value warning because Pune has 0 `Paneer Biryani` dishes in the dataset and fell into the constraint-negotiation branch. Updated `backend/app/services/agent.py` to proactively surface the high-value double-confirmation notice whenever a bulk order request is likely to exceed ₹2,000, bringing the score to 40/40.

---

## Deployment

Prepared deployment manifests:
- **Backend + MCP + PostgreSQL**: [Dockerfile](Dockerfile) and [render.yaml](render.yaml) (Render Blueprint)
- **Frontend**: [frontend/vercel.json](frontend/vercel.json) (Vercel)

To publish publicly:
1. Push this repository to a public GitHub repo named `twiggy-genie`.
2. Deploy `render.yaml` on Render (set `CORS_ORIGINS` to your Vercel URL, and optionally `GEMINI_API_KEY` for live Gemini function calling).
3. Deploy `frontend/` on Vercel with `VITE_API_BASE_URL` set to your Render HTTPS URL.

### Live Public Deployment (Railway + PostgreSQL)

- **Web Application**: https://twiggy-genie-web-production-484a540b.up.railway.app
- **Commerce API**: https://twiggy-genie-api-production-018226da.up.railway.app
- **Health Check**: https://twiggy-genie-api-production-018226da.up.railway.app/health
- **OpenAPI Docs**: https://twiggy-genie-api-production-018226da.up.railway.app/docs
- **Remote MCP Endpoint (Streamable HTTP)**: `https://twiggy-genie-api-production-018226da.up.railway.app/mcp`
- **Eval Token Endpoint**: `POST https://twiggy-genie-api-production-018226da.up.railway.app/api/eval/token`

---

## Known Limitations

- Gemini LLM mode requires a server-side `GEMINI_API_KEY`; without it, the app honestly operates in `deterministic_nlu` mode.
- User delivery coordinates default to dataset-derived city centroids when explicit `lat`/`lng` are omitted (`eta_source: "estimated_city_center"`).
- Bonus features (Group Genie, Hinglish/voice ordering, live weather) are intentionally deferred until mandatory deployment is live.
