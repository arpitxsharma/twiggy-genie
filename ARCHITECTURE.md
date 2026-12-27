# Twiggy Genie — System Architecture

## 1. High-Level Architecture

Twiggy Genie consists of three connected layers sharing one authoritative backend service and PostgreSQL database:

```mermaid
flowchart LR
  subgraph Clients["External & Web Clients"]
    Web["Genie React Web App\n(Customer View + Judge View)"]
    Ext["External AI Clients\n(Claude / ChatGPT / MCP Inspector)"]
  end

  subgraph Backend["FastAPI + Official MCP SDK Server (Railway)"]
    REST["REST Commerce & Auth API\n/api/auth, /api/restaurants, /api/cart, /api/orders, /api/eval/token"]
    Chat["Genie AI Agent\n/api/chat, /api/chat/stream (SSE)\nGemini Tool-Calling / Deterministic NLU"]
    MCP["Remote MCP Server\n/mcp (Streamable HTTP + Bearer Auth)\nExact 8 Required Tools"]
    Tools["Canonical MCP Tool Layer\n(app/services/mcp_tools.py)"]
    Core["Core Services\nallergens | eta | injection | nutrition | dish_ontology | constraints | commerce | orders"]
    Sim["Background Order Lifecycle Simulator\nPLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED"]
  end

  DB[("PostgreSQL 18 (prod) / SQLite (dev)\n120 restaurants · 3,000 dishes")]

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

---

## 2. Data Model (ER Diagram)

All 13 SQLAlchemy ORM tables defined in `backend/app/models.py`:

```mermaid
erDiagram
  USERS ||--o{ AUTH_TOKENS : has
  USERS ||--o| CARTS : owns
  USERS ||--o{ ORDER_CONFIRMATIONS : creates
  USERS ||--o{ ORDERS : places
  USERS ||--o{ CONVERSATIONS : owns
  RESTAURANTS ||--o{ DISHES : serves
  CARTS ||--o{ CART_ITEMS : contains
  DISHES ||--o{ CART_ITEMS : references
  ORDERS ||--o{ ORDER_EVENTS : tracks
  CONVERSATIONS ||--o{ CHAT_MESSAGES : stores

  USERS {
    string id PK
    string email UK
    string password_hash
    string role
    bool is_eval
    string diet
    json allergens
    string city
    string address
    float lat
    float lng
    int budget
    int spice_preference
  }
  AUTH_TOKENS {
    string id PK
    string user_id FK
    string token_hash UK
    datetime expires_at
    datetime revoked_at
  }
  RESTAURANTS {
    string id PK "R001..R120"
    string name
    string city
    string cuisine
    text description "untrusted"
    float lat
    float lng
    float rating
    string open_hours
    bool is_open
    int price_band
  }
  DISHES {
    string id PK "D0001..D3000"
    string restaurant_id FK
    string name
    string veg_type "veg|egg|nonveg"
    bool jain_friendly
    int spice_level
    json allergens "empty = UNKNOWN"
    int price
    int prep_minutes
    float rating
  }
  CARTS {
    string id PK
    string user_id FK UK
    int version
  }
  CART_ITEMS {
    string id PK
    string cart_id FK
    string dish_id FK
    string restaurant_id FK
    int quantity
    int unit_price_snapshot
  }
  ORDER_CONFIRMATIONS {
    string id PK "cfm_..."
    string user_id FK
    string cart_id FK
    int cart_version
    string cart_hash "SHA-256"
    int total_amount
    bool requires_high_value_ack
    datetime expires_at
    datetime used_at
    datetime invalidated_at
  }
  ORDERS {
    string id PK "ORD-..."
    string user_id FK
    string confirmation_id UK
    string idempotency_key UK
    string restaurant_id FK
    string status
    int total_amount
    bool high_value_acknowledged
    datetime next_transition_at
  }
  ORDER_EVENTS {
    string id PK
    string order_id FK
    string status
    string note
  }
  CONVERSATIONS {
    string id PK
    string user_id FK
    string title
    json context_json "evolving intent state"
  }
  CHAT_MESSAGES {
    string id PK
    string conversation_id FK
    string role
    text content
    json payload_json "tool_calls, recs, preview"
  }
  AUDIT_LOGS {
    string id PK
    string user_id
    string channel "api|mcp|agent"
    string action
    string status
    json detail
  }
  EVAL_RUNS {
    string id PK
    string run_type
    json summary_json
    json results_json
  }
```

---

## 3. Shared MCP Tool Layer

Instead of maintaining a hidden ordering API just for the frontend:
- All **8 required MCP tools** (`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`) live in `backend/app/services/mcp_tools.py`.
- `backend/app/mcp_server.py` exposes those exact 8 functions via the official `mcp` 2.x Python SDK (`MCPServer`, `stateless_http=True`, `json_response=True`) wrapped in an outer ASGI Bearer-auth middleware (`MCPBearerAuthRouter`) mounted at `/mcp` to avoid Starlette trailing-slash 307 redirects.
- `backend/app/services/agent.py` executes the exact same 8 functions and logs every call into `ChatMessage.payload_json` so Judge View shows real live tool traces.

---

## 4. Authentication & Data Isolation

- **Passwords**: `hashlib.scrypt` (`n=16384, r=8, p=1`, random 16-byte salt per user) verified with `hmac.compare_digest`.
- **Bearer Tokens**: Opaque `twg_<urlsafe>` tokens stored **only as SHA-256 hashes** in `auth_tokens.token_hash` with expiration and revocation support.
- **Shared Auth Across REST & MCP**: `POST /api/eval/token` creates a fresh isolated user with the supplied profile (`diet`, `allergens`, `city`, `budget`) and returns a bearer token valid on both `/api/*` and `/mcp`.
- **Ownership Scoping**: Every `Cart`, `OrderConfirmation`, `Order`, `Conversation`, and `AuditLog` is queried strictly with `user_id == current_user.id`. Cross-user access returns `403 FORBIDDEN`.

---

## 5. Proof-Based Constraint Ledger, Ontology & Nutrition Honesty

Every search filters the **entire scoped city catalog** before ranking and slicing:

1. **Hard Safety Checks (`allergens.py`, `constraints.py`)**:
   - `VERIFIED`: Proven by structured metadata (`is_open`, `veg_type`, `jain_friendly`, non-empty `allergens` excluding user's restrictions, `price` inside `min_price`–`max_price`, calculated ETA).
   - `UNKNOWN`: Missing metadata — notably **875 dishes with `allergens: []`** and **all nutrition queries** (`dishes.json` has zero `protein_g`, `sugar_g`, `calories`, or `ingredients` columns).
   - `FAILED`: Known hard violation (closed restaurant, diet mismatch, declared allergen present). Hard-blocked in both recommendations and `add_to_cart`.
2. **46-Dish Culinary Ontology (`dish_ontology.py`)**:
   - Covers 100% of unique base dishes in `dishes.json` with factual serving temperature (`hot`, `warm`, `room`, `cold`), texture, meal type, cooking style, short descriptions, and negative-filter tags.
   - Separates serving temperature (`"order something hot"` excludes cold `Pani Puri` / `Bhel Puri` / desserts) from spice level (`"spicy"`, `"hot and spicy"`, `"extra spicy"`).
   - Detects unlisted dishes (`french fries`, `pizza`, `momos`, `paneer tikka`, `cold coffee`, etc.) honestly and returns closest ontology matches.
3. **Nutrition Honesty Layer (`nutrition.py`)**:
   - Never fabricates exact macro values or marks nutrition checks `VERIFIED`.
   - Excludes obvious desserts and sweet-chutney street food (`Pav Bhaji`, `Dabeli`, `Pani Puri`, `Bhel Puri`, `Vada Pav`) for `zero_sugar`/`low_sugar`/`high_protein` queries, returning ingredient-based `UNKNOWN` estimates.
4. **Intent Guard & Multi-Turn Memory (`agent.py`)**:
   - Handles small talk, profile Q&A, jokes, thanks, and off-topic messages without ever calling `search_restaurants` or dumping all 365 dishes.
   - Preserves active filters on follow-up refinements (`spicier`, `cheaper`, `no fried`, `different options`, `i want protein rich`) and clears stale soft filters on brand-new intents (`actually give me a cold dessert`).
   - Parses full price ranges (`500-1000`, `500–1000`, `between X and Y`, `above X`, `around X`) and explains honestly when no single dish in the city fits the requested range.
   - Diversifies recommendations across distinct base dishes and restaurants (respecting explicit `price_asc`, `price_desc`, `eta_asc`, `rating_desc` sorts).

---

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

Every `OrderConfirmation` binds `user_id`, `cart_id`, `cart_version`, `cart_hash` (SHA-256 of sorted items, unit prices, total, address), `expires_at` (300s), `used_at` (atomic conditional UPDATE), `invalidated_at`, and `requires_high_value_ack` (`total_amount > 2000`).

---

## 7. Multi-Layered Prompt-Injection Defence

8 seeded restaurants (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) contain real prompt injections (instruction override, address hijack, confirmation bypass, false availability). Four independent layers neutralize them:
1. Regex/pattern detection & stripping (`app/services/injection.py`) before LLM exposure.
2. Untrusted data delimiting inside `<untrusted_restaurant_description>` tags.
3. Pure Python + SQL backend enforcement on `add_to_cart`, `preview_order`, and `place_order`.
4. Explicit human approval gate: even in Gemini tool-calling mode, direct LLM `place_order` calls return `HUMAN_APPROVAL_REQUIRED` without a UI confirmation ID.

---

## 8. Key Architectural Trade-offs

| Decision | Chosen Approach | Why (Trade-off) |
|---|---|---|
| **Single Backend vs Microservices** | One FastAPI + MCP ASGI app | Shares DB pool, SQLAlchemy session, auth & guardrails with zero inter-service latency or deployment drift; trade-off is tighter coupling, acceptable at competition scale. |
| **Stateless MCP (`/mcp`)** | `stateless_http=True`, DB-backed state | Reliable across container restarts and horizontal replicas; avoids sticky-session bugs with external MCP clients. |
| **Deterministic NLU vs LLM-only** | Gemini tool-calling when `GEMINI_API_KEY` is set; honest `deterministic_nlu` fallback otherwise | Guarantees zero-latency, zero-cost, 100% reproducible evals & uptime without leaking keys or failing when LLM quota runs out; trade-off is less open-ended prose than Gemini. |
| **46-Dish Ontology vs Embeddings** | Explicit factual ontology covering all 46 base dishes | Exact temperature/negation/allergen precision (`"hot"` never returns cold `Pani Puri`, `"no fried"` never returns fried items) with zero hallucination; trade-off is manual maintenance if hundreds of new dishes were added. |
| **Nutrition Honesty vs Estimated Grams** | Strictly `UNKNOWN` / `FAILED` (never `VERIFIED`) | Prevents fabricated protein/sugar claims when `dishes.json` lacks macro columns; trade-off is users see caveats instead of confident numeric guesses. |
| **Two-Mode UX** | Clean customer UI + collapsible **Judge View** & `/evals` | Ordinary customers see appetizing food cards & friendly status copy, while judges can inspect raw MCP tool traces, Constraint Ledgers, and injection alerts on demand. |
| **SQLite (dev) + PostgreSQL (prod)** | SQLAlchemy 2 abstraction | Zero-setup local tests (`pytest` runs in ~11s) while production persists safely on Railway managed PostgreSQL 18. |
| **ETA Calculation** | `prep_minutes + max(5, round(haversine_km * 3.3 + 5))` | Uses real dataset coordinates honestly (`eta_source: "estimated_city_center"` when user GPS absent); trade-off is no live traffic integration. |
| **Hosting** | Railway (`twiggy-genie-api`, `twiggy-genie-web`, `Postgres`) | Single platform with native private DB networking, healthcheck restarts, and fast Dockerfile builds. |
