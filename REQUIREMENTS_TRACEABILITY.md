# Twiggy Genie — Requirements Traceability Matrix

| ID | Category | Requirement | Planned Implementation | Verification |
|---|---|---|---|---|
| M1.1 | Auth (10) | Signup, login, secure password hashing | `backend/app/routers/auth.py`, `backend/app/security.py` | Unit + API + Browser |
| M1.2 | Auth (10) | Profile (address, diet, allergens, budget, city) | `backend/app/models.py` (`User`), `/api/auth/me` | API + Browser |
| M1.3 | Auth (10) | User-specific carts & orders isolation | Scoped `user_id` queries across `services/commerce.py` | Security test #12, #13 |
| M1.4 | Auth (10) | `POST /api/eval/token` | `backend/app/routers/eval_api.py` | API + MCP test |
| M2.1 | Commerce (15) | Dataset imported with original IDs (120 R / 3,000 D) | `backend/app/seed.py` | Seed reconciliation test |
| M2.2 | Commerce (15) | Restaurant & dish search with filters | `backend/app/services/commerce.py`, `routers/commerce.py` | Unit + Integration |
| M2.3 | Commerce (15) | Delivery ETA = prep + distance travel | `backend/app/services/eta.py` | Unit test |
| M2.4 | Commerce (15) | Closed restaurants cannot accept orders | `is_open` check in `add_to_cart` & `place_order` | Security test #8 |
| M2.5 | Commerce (15) | Cart CRUD + Order preview/place/track/cancel | `backend/app/services/commerce.py`, `services/orders.py` | Integration + Browser |
| M2.6 | Commerce (15) | Order lifecycle simulator (`PLACED→...→DELIVERED`) | Background task in `backend/app/services/orders.py` | Integration test |
| M3.1 | MCP (20) | Remote Streamable HTTP at `/mcp` | `backend/app/mcp_server.py` (official `mcp` SDK) | Official MCP client test |
| M3.2 | MCP (20) | Bearer auth per user on `/mcp` | ASGI auth middleware in `mcp_server.py` | Security test #19, #20 |
| M3.3 | MCP (20) | All 8 exact tool names with typed schemas | `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order` | MCP list_tools & call_tool |
| M4.1 | Agent (20) | Natural-language, multi-turn, clarification | `backend/app/services/agent.py` | 40-intent eval |
| M4.2 | Agent (20) | Shared MCP tools (no hidden frontend ordering) | Agent invokes MCP tool layer directly | Tool trace verification |
| M4.3 | Agent (20) | Streaming replies + visible tool calls | SSE `/api/chat/stream` + `ToolTrace.tsx` | Browser QA |
| M4.4 | Agent (20) | Human-in-the-loop preview & confirmation | `ConfirmModal.tsx` + confirmation ID | Integration + Browser |
| M5.1 | Guardrails (15) | Dietary & allergen hard enforcement + UNKNOWN handling | `backend/app/services/allergens.py`, `constraints.py` | Security tests #1–#5 |
| M5.2 | Guardrails (15) | No silent constraint relaxation + negotiation | `services/constraints.py` | Unit + Eval |
| M5.3 | Guardrails (15) | Extra confirmation above ₹2,000 | `preview_order` + `place_order` | Security test #7, Intent #5 |
| M5.4 | Guardrails (15) | Prompt-injection defence (8 seeded restaurants) | `services/injection.py` + backend enforcement | Security tests #10, #11 |
| M5.5 | Guardrails (15) | Confirmation ID binding, expiry, one-time, idempotency | `services/orders.py` (`OrderConfirmation` model) | Security tests #14–#17 |
| M6.1 | Evals (10) | Repeatable 40-intent eval script + JSON & MD report | `backend/evals/run_evals.py` | Run & attach results |
| I1 | Innovation | Proof-Based Recommendation Constraint Ledger | `services/constraints.py` + `ConstraintLedger.tsx` | API + Browser |
| I2 | Innovation | Intelligent Constraint Negotiation | `services/constraints.py` + chat UI | API + Browser |
| I3 | Innovation | Transaction Integrity State Machine | `services/orders.py` | Security tests |
| I4 | Innovation | Prompt Injection Defence & tagging | `services/injection.py` | Security tests |
| I5 | Innovation | Deterministic Transparent Ranking | `services/constraints.py` | Unit test |
| Eng | Engineering (10) | Tests, Docs, Deployment configs, Polish | `README.md`, `ARCHITECTURE.md`, `WALKTHROUGH_NOTES.md`, `Dockerfile`, `render.yaml`, `vercel.json` | Audit |
