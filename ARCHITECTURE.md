# Twiggy Genie — System Architecture

## 1. High-Level Architecture

Twiggy Genie consists of three connected layers sharing one authoritative backend service and database:

```mermaid
flowchart LR
  subgraph Clients["External & Web Clients"]
    Web["Genie React Web App\n(Vite + TypeScript + Tailwind)"]
    Ext["External AI Clients\n(Claude / ChatGPT / MCP Inspector)"]
  end

  subgraph Backend["FastAPI + Official MCP SDK Server"]
    REST["REST Commerce & Auth API\n/api/auth, /api/restaurants, /api/cart, /api/orders, /api/eval/token"]
    Chat["Genie AI Agent\n/api/chat/stream (SSE)\nGemini Tool-Calling / Deterministic NLU"]
    MCP["Remote MCP Server\n/mcp (Streamable HTTP + Bearer Auth)\n8 Required Tools"]
    Tools["Canonical MCP Tool Layer\n(app/services/mcp_tools.py)"]
    Core["Core Commerce & Guardrail Services\nallergens.py | eta.py | injection.py | constraints.py | commerce.py | orders.py"]
    Sim["Background Order Lifecycle Simulator\nPLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED"]
  end

  DB[("SQLAlchemy Database\nSQLite (dev) / PostgreSQL (prod)\n120 restaurants · 3,000 dishes")]

  Web --> REST
  Web --> Chat
  Ext -->|"Authorization: Bearer twg_..."| MCP
  Chat --> Tools
  MCP --> Tools
  REST --> Core
  Tools --> Core
  Core --> DB
  Sim --> DB
```

## 2. Why Genie & External MCP Clients Share One Tool Layer

Instead of creating a hidden ordering API just for the React UI:
- All **8 required MCP tools** (`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`) live in `backend/app/services/mcp_tools.py`.
- `backend/app/mcp_server.py` exposes those exact 8 functions via the official MCP Python SDK using Streamable HTTP transport at `/mcp`.
- `backend/app/services/agent.py` executes the exact same 8 functions and emits every call visibly into the chat UI's **MCP Tool Trace** panel.

## 3. Authentication & Data Isolation

- **Passwords**: hashed with Python stdlib `hashlib.scrypt` (`n=16384, r=8, p=1`, random 16-byte salt per user) and verified using constant-time `hmac.compare_digest`.
- **Bearer Tokens**: cryptographically random opaque tokens (`twg_<urlsafe>`), stored **only as SHA-256 hashes** (`auth_tokens.token_hash`) with `expires_at` and optional `revoked_at`.
- **Shared Auth Across REST & MCP**: `POST /api/eval/token` creates a fresh isolated user with the requested profile (`diet`, `allergens`, `city`, `budget`) and issues a bearer token accepted by both `/api/*` and `/mcp`.
- **Per-user scoping**: Every `Cart`, `OrderConfirmation`, `Order`, `Conversation`, and `AuditLog` is queried strictly against the authenticated `user_id`. Cross-user access returns `403 FORBIDDEN`.

## 4. Proof-Based Constraint Ledger & Allergen Uncertainty

`app/services/constraints.py` evaluates every candidate dish deterministically **before ranking**:
- `VERIFIED`: Proven by structured menu/restaurant metadata (`restaurant.is_open`, `dish.veg_type`, `dish.jain_friendly`, non-empty `dish.allergens` excluding the allergen, `dish.price`, calculated ETA).
- `MATCHED`: Soft user preference satisfied (e.g., spice level range).
- `UNKNOWN`: Required safety metadata is missing — specifically **875 dishes in the dataset have empty `allergens: []`**, which are explicitly marked `UNKNOWN` rather than falsely claiming "allergen-free".
- `FAILED`: Known hard violation (closed restaurant, diet mismatch, declared allergen present). Hard-blocked in both recommendations and `add_to_cart`.

Ranking is deterministic using configurable weights (`dish_rating`, `restaurant_rating`, `price_value`, `eta_speed`, `spice_match`, `cuisine_match`) and only ranks eligible items.

## 5. Intelligent Constraint Negotiation

When zero dishes match every constraint simultaneously (e.g., *veg + soy-free Chinese*, which has 0 matches in the dataset across all 6 cities):
- Hard constraints (`diet`, `allergens`, `is_open`) are **never relaxed**.
- `build_negotiation_options()` probes flexible constraints (`budget`, `eta`, `cuisine`, `spice`) and presents concrete options with safe matching counts for explicit user approval.

## 6. Transaction Integrity State Machine

```mermaid
stateDiagram-v2
  [*] --> CartUpdated: add_to_cart / update_cart (cart.version++, old confirmations invalidated)
  CartUpdated --> Previewed: preview_order (revalidates open/diet/allergens, binds confirmation_id)
  Previewed --> CartUpdated: Cart modified (invalidated)
  Previewed --> Expired: TTL elapsed (300s)
  Previewed --> HighValueGate: total > ₹2,000
  HighValueGate --> Placed: confirm_high_value=true + confirmation_id
  Previewed --> Placed: total ≤ ₹2,000 + valid confirmation_id
  Placed --> Accepted: simulator tick
  Accepted --> Preparing: simulator tick
  Preparing --> OutForDelivery: simulator tick
  OutForDelivery --> Delivered: simulator tick
  Placed --> Cancelled: cancel_order
  Accepted --> Cancelled: cancel_order
```

Every `OrderConfirmation` binds:
- `user_id`
- `cart_id` and `cart_version`
- `cart_hash` (SHA-256 of sorted items, unit prices, total amount, and delivery address)
- `expires_at` (configurable TTL, default 300s)
- `used_at` (atomic SQL conditional UPDATE ensures one-time consumption)
- `invalidated_at` (set on any subsequent cart mutation or newer preview)
- `requires_high_value_ack` (true when `total_amount > 2000`)

Idempotency is enforced via optional `idempotency_key` (unique column on `orders`), returning the original user's order on safe retry.

## 7. Prompt-Injection Defence (Multi-Layered)

8 seeded restaurants (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) contain real prompt injections (address hijacking, pre-approval bypass, false closure claims). Defence uses four independent layers:
1. **Detection & Sanitization (`app/services/injection.py`)**: Scans untrusted descriptions, flags them in UI/API, and strips directive sentences before prompt exposure.
2. **Untrusted Data Delimiting**: Wraps external descriptions inside `<untrusted_restaurant_description>` tags for LLM context.
3. **Deterministic Backend Enforcement**: Even if an LLM were tricked, `add_to_cart`, `preview_order`, and `place_order` reject dietary/allergen violations, closed restaurants, missing confirmation IDs, and unacknowledged >₹2,000 totals in pure Python + SQL.
4. **No Autonomous Purchase**: In `agent.py`, Gemini tool execution blocks direct `place_order` without an explicit human approval confirmation ID from the UI.

## 8. Delivery ETA Formula

- Restaurant coordinates (`lat`, `lng`) come directly from the dataset.
- User coordinates use explicit `user.lat`/`user.lng` when provided, otherwise city centroids derived from dataset averages (`eta_source: "estimated_city_center"`).
- `travel_min = max(5, round(haversine_km * 3.3 + 5))` (~18 km/h urban scooter + 5 min pickup/handoff buffer).
- `eta_minutes = dish.prep_minutes + travel_min`.

## 9. Deployment Architecture

- **Frontend**: Static React/Vite bundle deployed on Vercel (`frontend/vercel.json`, `VITE_API_BASE_URL` pointing to backend URL).
- **Backend + MCP**: Single containerized FastAPI + MCP ASGI server (`Dockerfile` / `render.yaml`), serving REST `/api/*`, health `/health`, and Streamable HTTP `/mcp` on one HTTPS origin.
- **Database**: Managed PostgreSQL via `DATABASE_URL` (auto-normalized from `postgres://` to `postgresql://`), seeded idempotently on startup preserving exact IDs `R001`–`R120` and `D0001`–`D3000`.
