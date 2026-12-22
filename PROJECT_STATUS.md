# Status
Implemented, tested locally: restriction gate, ₹2,000 password approval, REST API, 8 MCP tools, web app pages, group ordering, preference memory, SSE streaming, Hinglish rules (+Devanagari word map), central image mapping, Groq agent / Twilio / weather logic against local stubs, voice UI (mock-engine browser test), weather forecast + stale-cache handling.
AI provider: Groq free tier only (Anthropic path removed). Without GROQ_API_KEY the rule-based Genie is used.
Voice rule: a voice message can never confirm an order; only the Yes button does.
External verification PENDING: live Groq, live weather, live Twilio, real microphone (docs/VOICE_TEST_CHECKLIST.md), MCP clients (Claude Desktop, Cursor, Inspector), Docker, Render.
MISSING: recipes, PostgreSQL/Neon with migrations, Vercel (not suited), structured logging, 15 hidden-style scenarios.
Last tests: safety 20/20, api 18/18, group 15/15, core 10/10, hinglish 35/35, held-out 27/34 first run (34/34 after fixes), weather 11/11, integrations 23/23, voice 16/16 (mock), MCP security 13/13, intents 32/40 (rules), ui pass.
