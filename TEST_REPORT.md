# Test report

Only tests that were actually run. Environment: Linux sandbox, Python 3.12, **no internet** and no Groq, weather or Twilio keys. Server started fresh (empty database) from this tree. Groq, Twilio and weather tests use local stand-ins, not the live services.

| Suite | Result |
|---|---|
| `tests/safety.py` | 24/24 |
| `tests/weather.py` | 11/11 |
| `tests/api.py` | 18/18 |
| `tests/core.py` | 10/10 |
| `tests/group.py` | 15/15 |
| `tests/group_approval.py` | 12 PASS, 0 FAIL |
| `tests/g3_tracking.py` | 17 PASS, 0 FAIL |
| `tests/scenarios.py` (real MCP client) | 17/17 |
| `tests/hinglish.py` | 35/35 |
| `tests/hinglish_heldout.py` | 34/34 (tuned after its first run; no longer independent) |
| `tests/integrations.py` (Groq/Twilio stubs, weather, images) | 24/24 |
| `tests/run.py` MCP security checks | 13/13 |
| `tests/run.py` 40 official intents (rule-based, no model) | 32/40 passed |
| `tests/auth_ui.py` (browser) | 23/23 |
| `tests/voice.py` (browser, mock speech engine) | 16/16 |
| `tests/ui.py` (browser) | Passed with 3 console errors that are only `ERR_NAME_NOT_RESOLVED` for `unpkg.com` (the map library; the sandbox has no internet). Re-run on a machine with internet to confirm a clean pass. |
| MCP Inspector CLI (`npx @modelcontextprotocol/inspector --cli ... --method tools/list` with a Bearer token) | 8 tools listed, every tool has an `outputSchema`. Without a token the server answers 401 with `WWW-Authenticate: Bearer`, and Inspector then asks for OAuth (not tested further). |
| `tests/m6_eval.py`, `tests/m6_eval_v2.py` | 29/29 each, **rule-based mode only** (`Modes: {'rules': 29}`), not LLM results. Cost not measured. |

## Before the fixes (on `a445526`, same environment)
`api` 17/18 (`agent_loop`), `integrations` 22/24 (`groq_flow`, `llm_preview_chat_yes_once`), `run.py` could not finish (a peanut-allergic user could not preview any order: every dish with `allergens: []` was rejected as unverifiable), `ui.py` and `voice.py` could not sign up (old form).

## Not verified
Live Groq responses and the live-agent evaluation (`tests/eval_agent.py` does not exist in this repo; the M6 scripts ran in rule-based mode), live weather, live Twilio delivery, real microphone and Hindi/Hinglish recognition quality, Claude Desktop and Cursor against this server, Docker build, any deployed URL.
