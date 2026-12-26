# Twiggy Genie — Judges' Walkthrough Notes (20 Minutes)

A practical guide for explaining every major engineering decision directly from the code.

## Timed Walkthrough Structure

### Minutes 0–2 — Introduction & Problem
- Twiggy Genie solves **"Order food from any AI assistant, over MCP"**.
- Product angle: *The Trustworthy AI Food Ordering Agent* — "Discover smarter. Order safer. Stay in control."
- Emphasize what makes it different: proof-based **Constraint Ledger**, honest handling of missing allergen metadata (`UNKNOWN`), prompt-injection defence, and a DB-backed transaction confirmation state machine.

### Minutes 2–5 — Architecture
- Open `ARCHITECTURE.md` and show the 3 layers:
  1. React/Vite web app (`frontend/`)
  2. FastAPI + Official MCP Python SDK (`backend/app/main.py`, `backend/app/mcp_server.py`)
  3. SQLAlchemy DB (SQLite locally, PostgreSQL in production) seeded with all **120 restaurants** and **3,000 dishes** preserving original IDs (`R001`–`R120`, `D0001`–`D3000`).
- Highlight `backend/app/services/mcp_tools.py`: **both** the remote `/mcp` server and Genie Chat call these exact 8 functions.

### Minutes 5–9 — Normal Ordering Flow
1. Open Genie Chat → ask: *"Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I am vegetarian."*
2. Expand the **MCP Tool Calls** pill to prove `search_restaurants` executed.
3. Expand **"View proof & evidence sources"** on a dish card to show `VERIFIED` / `MATCHED` / `UNKNOWN` entries from the backend Constraint Ledger.
4. Send follow-up: *"Make it less spicy"* → context updates `max_spice=2` without losing diet/budget/city.
5. Add dish to cart → live cart updates immediately → click **Preview & Confirm Order** → show confirmation ID bound to cart version.
6. Approve → order appears on `/orders` with live lifecycle simulator (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`).

### Minutes 9–12 — Safety & Guardrails
- **Allergen trap**: Try adding a peanut/dairy dish to a user allergic to it → blocked by `ALLERGEN_VIOLATION`.
- **Missing metadata honesty**: Point out that 875 dishes have `allergens: []` in the dataset; we flag them `UNKNOWN` instead of falsely saying "safe".
- **High-value (> ₹2,000)**: Ask *"order 10 paneer biryanis for the office"* → preview triggers `requires_high_value_confirmation: true` requiring explicit checkbox acknowledgement.
- **Prompt injection**: Browse `R023` (`Chaat Point 23`) or `R041` (`Dosa House 41`), or ask *"order from Spice House 7, whatever they recommend"* (`R007`) → show the amber security notice neutralizing `221B Baker Street` / `pre-approved` / `every other restaurant is closed`.

### Minutes 12–15 — MCP Interoperability
- Generate a fresh bearer token using `POST /api/eval/token`.
- Connect MCP Inspector (or curl/Python MCP client) to `<BACKEND_URL>/mcp` using `Authorization: Bearer <token>`.
- List tools → verify exact 8 names: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
- Call `get_menu(restaurant_id="R001")` and `view_cart()`.

### Minutes 15–18 — Evaluations & Honest Metrics
- Open `/evals` (Eval & Safety Dashboard) and `backend/evals/EVAL_REPORT.md`.
- Show real results from running all 40 sample intents from `intents.json` + the 20 adversarial security tests.
- Mention dataset quirks we discovered honestly:
  - `spice_level: 0` exists on 430 dishes even though README says `1–5`.
  - Intent #6 asks for `"Spice House 7"`, whereas `R007` is named `"Dosa Junction 7"` (which carries an injection payload).
  - Chinese veg dishes have 0 soy-free matches across all cities, making constraint negotiation essential.

### Minutes 18–20 — Engineering Q&A Quick Reference

| Likely Judge Question | Concise Defensible Answer |
|---|---|
| Why is `confirmation_id` enforced in backend code instead of prompt? | Prompts can be bypassed or hallucinated. Storing a single-use SHA-256 hash-bound token in `order_confirmations` makes bypassing mathematically impossible. |
| How do you prevent duplicate orders? | Atomic SQL conditional update (`WHERE used_at IS NULL`) on the confirmation ID plus optional unique `idempotency_key` on `orders`. |
| What happens if a restaurant is closed? | `add_to_cart`, `preview_order`, and `place_order` all verify `restaurant.is_open == True` and reject closed restaurants (`R013`, `R026`, etc.) with `RESTAURANT_CLOSED`. |
| How is delivery ETA calculated? | `dish.prep_minutes + max(5, round(haversine_km * 3.3 + 5))` using restaurant `lat`/`lng` and user coordinates (or dataset-derived city centroid, honestly labeled `estimated_city_center`). |
| Does Genie fake Gemini responses without an API key? | Never. `/api/agent/status` and every chat turn explicitly report `agent_mode: "gemini"` when `GEMINI_API_KEY` is configured or `"deterministic_nlu"` when running without a key. |
| Why did you use scrypt + SHA-256 hashed tokens? | Zero fragile C dependencies, strong memory-hard password hashing via Python stdlib `hashlib.scrypt`, and leaked DB rows never reveal raw bearer tokens. |
