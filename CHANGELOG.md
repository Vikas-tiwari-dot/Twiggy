# Changelog

## Hardening pass on top of `a445526`

**Fixed**
- **Allergen rule blocked safe dishes.** `why_not()` treated an empty `allergens` list as "unverifiable", so any user with a declared allergy could not add the 875 of 3,000 dishes the dataset marks as having no allergens (`allergens: []`). An empty list now means verified none. Missing, non-list, empty-label or unknown-label data still fails closed. (`app.py`)
- **Name cross-check.** A dish whose name implies a declared allergen (peanut, tree nut, shellfish, dairy, egg words) is blocked even if its allergen field omits it. The dataset has no ingredient field, so this is the available cross-check. (`app.py`)
- **MCP tool count reduced from nine to eight.** `get_usual_orders` was exposed over MCP. It is now `GET /api/usual-orders`; the agent still reaches it through a REST-backed helper. `tools/list` returns exactly the eight required tools. (`app.py`, `agent.py`)
- **Stale tests.** The agent tests still assumed the model calls `preview_order`; the server now builds the preview and withholds `preview_order` and `place_order` from the model. Tests now assert that flow, including that model-issued calls are refused. The browser tests used the old one-page signup and now drive the three-step form.

**Added tests**
- `tests/safety.py`: empty allergen list is safe, missing or unknown allergen data fails closed, name-implied allergens block, listed allergens block.
- `tests/scenarios.py`: a peanut and dairy allergic user can add a dish with an empty allergen list; the tool list is exactly the eight required tools.
- `tests/auth_ui.py`: sign-in and three-step sign-up page (new).
- `tests/api.py`, `tests/integrations.py`, `tests/ui.py`, `tests/voice.py`: updated as above.

**Added:** `.env.example` (the repository had none, although the README refers to it).

**Unchanged:** dashboard, auth page, Groq agent, weather, voice, group ordering, preference memory, delivery tracking and map code were not modified.
