# Status
Implemented, tested locally: restriction gate, ₹2,000 password approval, REST API, 8 MCP tools, web app pages, group ordering, preference memory, SSE streaming, Hinglish rules (+Devanagari word map), central image mapping, Groq agent / Twilio / weather logic against local stubs, voice UI (mock-engine browser test), weather forecast + stale-cache handling.
AI provider: Groq free tier only (Anthropic path removed). Without GROQ_API_KEY the rule-based Genie is used.
Voice rule: a voice message can never confirm an order; only the Yes button does.
External verification PENDING: live Groq, live weather, live Twilio, real microphone (docs/VOICE_TEST_CHECKLIST.md), MCP clients (Claude Desktop, Cursor, Inspector), Docker, Render.
Batch 2 (base fb7b556): typed MCP input/output schemas, optional search_restaurants city/max_price/query, WWW-Authenticate on 401, JSON event logs, tests/scenarios.py (15 scenarios, real MCP client, 16/16).
MISSING: recipes, PostgreSQL/Neon with migrations, Vercel (not suited), structured logging, recipes UI.
Last tests: safety 20/20, api 18/18, group 15/15, core 10/10, hinglish 35/35, held-out 27/34 first run (34/34 after fixes), weather 11/11, integrations 23/23, voice 16/16 (mock), MCP security 13/13, intents 32/40 (rules), ui pass.

## Hardening pass (on a445526)
Fixed: empty allergen list no longer blocks safe dishes (name cross-check added); MCP exposes exactly 8 tools (`get_usual_orders` moved to REST); stale agent/browser tests updated. See CHANGELOG.md and TEST_REPORT.md.
Still unverified here: live Groq, live weather, live Twilio, real microphone, MCP clients (Claude Desktop, Cursor), Docker build, deployment, PostgreSQL (not implemented).
