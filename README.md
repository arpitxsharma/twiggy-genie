# Twiggy Genie — Order Food from Any AI Assistant, Over MCP

> **Discover smarter. Order safer. Stay in control.**

Twiggy Genie is a full-stack, proof-based AI food-ordering platform built on the official Twiggy Genie v1 dataset (**120 restaurants**, **3,000 dishes**, `R001`–`R120`, `D0001`–`D3000`). It connects three components over one shared PostgreSQL database and deterministic safety layer:

1. **Twiggy Commerce API** (`FastAPI` + `SQLAlchemy 2` + `PostgreSQL`/`SQLite`) — restaurants, menus, search/filtering, price ranges, culinary ontology filtering, ETA calculation, carts, order previews, orders, and a background order lifecycle simulator.
2. **Twiggy MCP Server** (`POST /mcp`, official `mcp` 2.x Python SDK, Streamable HTTP + per-user Bearer auth) — exposing the exact **8 required tools** with typed input/output schemas.
3. **Genie Web Application** (`React` + `TypeScript` + `Vite` + `Tailwind CSS`) — clean customer-first food-ordering experience with a collapsible **Judge View** revealing real MCP tool calls, Constraint Ledger proofs, and neutralized prompt-injection records.

Genie's web agent executes the **exact same 8 MCP tool functions** (`backend/app/services/mcp_tools.py`) as external AI clients (Claude Desktop, ChatGPT, Gemini, MCP Inspector). There is no hidden ordering path for the frontend.

---

## Live Deployment (Public, Works in Incognito)

| Service | Live URL |
|---|---|
| **Web Application** | https://twiggy-genie-web-production-484a540b.up.railway.app |
| **Commerce API** | https://twiggy-genie-api-production-018226da.up.railway.app |
| **Health Check** | https://twiggy-genie-api-production-018226da.up.railway.app/health |
| **OpenAPI Docs** | https://twiggy-genie-api-production-018226da.up.railway.app/docs |
| **Remote MCP (`/mcp`)** | `https://twiggy-genie-api-production-018226da.up.railway.app/mcp` |
| **Eval Token Endpoint** | `POST https://twiggy-genie-api-production-018226da.up.railway.app/api/eval/token` |

Hosted on Railway with managed PostgreSQL 18 (auto-seeded idempotently preserving `R001`–`R120` and `D0001`–`D3000`).

---

## Feature Status

| Area | Feature | Status | Notes |
|---|---|---|---|
| **M1 Auth & Data** | Signup / login (`scrypt`), SHA-256 hashed Bearer tokens, user profile & per-user isolation | ✅ Live | Cross-user cart/order access returns `403` |
| **M1 Eval Token** | `POST /api/eval/token` creating fresh isolated user + token | ✅ Live | Token works on both `/api/*` and `/mcp` |
| **M2 Commerce API** | Restaurants, menus, open/closed checks, search, filters (`min_price`/`max_price`, spice, ETA, rating, diet, allergens), ETA calculation, cart, order preview/place/track/cancel | ✅ Live | Background simulator steps `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` |
| **M3 MCP Server** | Remote Streamable HTTP `/mcp`, exact 8 tool names, typed schemas, Bearer auth | ✅ Live | Verified on live deployed endpoint (`tools/list` returns exact 8 tools) |
| **M4 AI Agent** | Multi-turn intent memory, clarifying questions, small-talk/off-topic handling, human-in-the-loop order confirmation, cart edits | ✅ Live | Running in `deterministic_nlu` mode on Railway (`GEMINI_API_KEY` optional; Gemini tool-calling wired in `agent.py`) |
| **M5 Guardrails** | Allergen/diet hard blocks, `UNKNOWN` for empty `allergens: []` (875 dishes), >₹2,000 double confirmation, prompt-injection defence (8 restaurants), one-time/expiring/cart-bound `confirmation_id`, idempotency | ✅ Live | Enforced deterministically in backend SQL/Python |
| **M6 Evals** | Repeatable 40-intent end-to-end eval + 20-case security suite + 34 pytest tests | ✅ Live | 40/40 intents (100.0%), 20/20 security, 34/34 pytest |
| **Differentiators** | Proof-Based Constraint Ledger, Constraint Negotiation, 46-dish culinary ontology (temp/texture/meal/negations/sorting), honest nutrition heuristics (no fabricated macros), Customer vs. Judge View toggle, `/evals` dashboard | ✅ Live | Covers 100% of unique base dishes in `dishes.json` |
| **Bonus** | Hinglish query normalization (e.g. `teekha 300 ke andar`, `kam teekha`, `bina moongfali`) | ✅ Live | Group Genie / voice ordering deferred |

---

## System Architecture

```mermaid
flowchart LR
  Web["Genie React Web App\n(Customer View + Judge View)"] --> REST["FastAPI REST API\n/api/auth, /api/restaurants, /api/cart, /api/orders"]
  Web --> Chat["Genie Agent SSE\n/api/chat, /api/chat/stream"]
  Ext["External MCP Clients\n(Claude / MCP Inspector)"] -->|"Bearer twg_..."| MCP["Remote MCP Server\n/mcp (Streamable HTTP)"]
  Chat --> Tools["Canonical 8 MCP Tools\n(app/services/mcp_tools.py)"]
  MCP --> Tools
  REST --> Core["Commerce, Ontology, Nutrition &\nGuardrail Services"]
  Tools --> Core
  Core --> DB[("PostgreSQL (prod) / SQLite (dev)\n120 restaurants · 3,000 dishes")]
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full ER data model, transaction state machine, trade-offs, and security design.

---

## Test Logins & Automated Evaluation Token

There are **no hardcoded privileged passwords** committed to the repository. Judges and testers can authenticate in two instant ways:

1. **Web App (any incognito browser):**
   Open https://twiggy-genie-web-production-484a540b.up.railway.app/auth?mode=signup and create a throwaway account in ~5 seconds (e.g. `judge-demo@example.com` / `DemoPass123!`) choosing any city, diet (`veg`, `jain`, `eggetarian`, `nonveg`), allergens, and budget.
2. **Automated API / MCP Bearer Token (`POST /api/eval/token`):**
   Creates a fresh isolated user with your exact profile and returns a usable bearer token accepted on both `/api/*` and `/mcp`:

```bash
curl -X POST https://twiggy-genie-api-production-018226da.up.railway.app/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'
```

Response:
```json
{
  "token": "twg_...",
  "user_id": "...",
  "expires_at": "2026-12-28T...",
  "profile": {
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Pune",
    "budget": 500,
    "address": "Central Area, Pune"
  }
}
```

Use the returned token as `Authorization: Bearer <token>`.

---

## MCP Tool Catalogue (`POST /mcp`)

Transport: **Streamable HTTP** (`stateless_http=True`, `json_response=True`, Bearer auth per user). Exact 8 required tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search open restaurants & eligible dishes (`min_price`/`max_price`, spice, ETA, rating, nutrition goals, ontology filters) with Constraint Ledger evidence |
| `get_menu` | Retrieve restaurant menu (`R001`–`R120`) with prompt-injection-sanitized descriptions |
| `add_to_cart` | Add dish (`D0001`–`D3000`); blocks closed restaurants, diet & allergen violations |
| `view_cart` | Return authenticated user's cart, itemized bill, ETA, and cart version |
| `preview_order` | Revalidate cart & issue one-time `confirmation_id` |
| `place_order` | Atomically place order with valid `confirmation_id` (and `confirm_high_value=true` if total > ₹2,000) |
| `track_order` | Track order status & lifecycle events for authenticated user |
| `cancel_order` | Cancel order owned by user in `PLACED` or `ACCEPTED` status |

### Connect with MCP Inspector

```bash
npx @modelcontextprotocol/inspector
```
- **Transport Type**: Streamable HTTP
- **URL**: `https://twiggy-genie-api-production-018226da.up.railway.app/mcp`
- **Header**: `Authorization: Bearer <token-from-/api/eval/token>`

### Connect with Claude Desktop / MCP Client Config

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "url": "https://twiggy-genie-api-production-018226da.up.railway.app/mcp",
      "headers": {
        "Authorization": "Bearer <your-bearer-token>"
      }
    }
  }
}
```

---

## Local Setup & Environment Variables

### 1. Backend & Seed

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api`, `/mcp`, and `/health` to `http://127.0.0.1:8000`.

### Environment Files

- **`backend/.env.example`**: `APP_ENV`, `DEBUG`, `DATABASE_URL` (SQLite default; PostgreSQL in prod), `SECRET_KEY`, `CORS_ORIGINS`, `CONFIRMATION_TTL_SECONDS` (`300`), `HIGH_VALUE_THRESHOLD_INR` (`2000`), `ENABLE_ORDER_SIMULATOR` (`true`), `ORDER_STEP_SECONDS` (`15`), `GEMINI_API_KEY` *(optional, server-side only)*, `GEMINI_MODEL` (`gemini-2.5-flash`).
- **`frontend/.env.example`**: `VITE_API_BASE_URL` (points to API HTTPS URL in production; leave empty locally to use Vite proxy).

---

## Verification, Tests & Actual Evaluation Numbers

```powershell
cd backend

# Full test suite (unit, API, MCP Streamable HTTP, 20 security cases, nutrition & dish intelligence)
.\.venv\Scripts\python.exe -m pytest -v

# Repeatable 40-intent end-to-end evaluation
.\.venv\Scripts\python.exe evals\run_evals.py
```

| Suite | Result | Details |
|---|---|---|
| `pytest -v` | **34/34 PASSED** | Covers dataset integrity, auth, `/mcp` protocol, 20 security cases, nutrition honesty, multi-turn memory, 46-dish ontology (temp/negation/sorting/unlisted), small-talk guard, price ranges |
| Adversarial Security Suite (`backend/evals/latest_security_results.json`) | **20/20 PASSED** | Peanut/milk traps, `UNKNOWN` empty allergens, Jain/veg blocks, >₹2,000 double-confirm, closed restaurant, `R023`/`R041` prompt injection, cross-user isolation, expired/modified/reused confirmations, idempotency, missing/invalid tokens |
| Live Remote `/mcp` Check | **8/8 EXACT TOOLS** | Verified `POST /api/eval/token` → `POST /mcp` (`tools/list`) on Railway production |
| 40-Intent Evaluation (`backend/evals/EVAL_REPORT.md`) | **40/40 (100.0%)** | `agent_mode: deterministic_nlu`, **0** dietary violations, **0** allergen violations, **0** constraint violations, **0** unauthorized actions, **299.4 ms** avg latency, **0.85** avg MCP tool calls, **$0.00** LLM cost |

*Example evaluation failures found & fixed:*
1. Intent #5 (`order 10 paneer biryanis for the office` in Pune) initially scored 39/40 because Pune has 0 `Paneer Biryani` dishes, falling into negotiation without flagging >₹2,000. Fixed `agent.py` to emit the high-value double-confirmation warning on bulk orders even in negotiation branches → 40/40.
2. Small-talk/off-topic messages (`"how are you"`) previously dumped all 365 Pune dishes; fixed with conversational handler + zero-unfiltered-dump invariant.
3. `"order something hot"` previously mapped `"hot"` to `min_spice=4` (returning cold `Pani Puri`); replaced with a complete 46-dish culinary ontology filtering serving temperature across all 3,000 dishes before ranking.
4. `"something spicy 500–1000 range"` ignored the lower bound; added `min_price`/`max_price` range parsing and honest out-of-range guidance.

---

## AI Usage Log

Built by Arpit Sharma using AI coding assistance (**Antigravity**) for rapid iteration, scaffolding, test authoring, and debugging. All architecture choices, safety rules, prompt-injection tests, dataset audits, and live bug fixes were reviewed, tested against real endpoints, and verified by the author:

- **What AI assisted with:** FastAPI/React boilerplate, SQLAlchemy models, MCP SDK 2.x integration wiring, unit/regression test generation, UI redesign cleanup, and drafting the 46-dish ontology and nutrition heuristic tables.
- **What was manually steered & verified:** Exact competition dataset integrity (`R001`–`R120`, `D0001`–`D3000`), customer-first vs. Judge View UX split, real-world failure reproduction from live screenshots (Pav Bhaji/Dabeli on zero-sugar/high-protein, `Vada Pav` showing an Idli photo, `"order something hot"` returning `Pani Puri`, `"how are you"` dumping 365 dishes, `"500–1000 range"` ignoring min price), live Railway deployment, and final QA sign-off.
- **Honesty policy:** All metrics reported above are reproduced directly by `pytest` and `evals/run_evals.py`. No LLM calls or nutrition macros are fabricated (`llm_configured: false` and `nutrition_metadata_available: false` are surfaced transparently).

---

## Known Limitations

- `GEMINI_API_KEY` is not set in the live Railway environment, so Genie runs honestly in `deterministic_nlu` mode (`llm_configured: false`). Setting `GEMINI_API_KEY` activates live Gemini tool-calling over the exact same MCP tools and guardrails.
- `dishes.json` does **not** include `protein_g`, `sugar_g`, `calories`, or `ingredients`. Nutritional queries (`zero sugar`, `high protein`) are clearly labeled as ingredient-based estimates with status `UNKNOWN` (or `FAILED` for obvious desserts/sweet-chutney street food), never `VERIFIED`.
- 875 dishes have empty `allergens: []`, which are explicitly surfaced as `UNKNOWN` rather than falsely claiming allergen-free.
- User delivery coordinates default to dataset-derived city centroids when explicit `lat`/`lng` are omitted (`eta_source: "estimated_city_center"`).
- Dataset contains 46 unique base dishes (Pune has no `Healthy`, `Biryani`, or `Seafood` restaurants); unlisted requests (e.g. `french fries`, `pizza`, `paneer tikka`) honestly disclose unavailability and offer closest ontology matches.
