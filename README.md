# Twiggy Genie

Order food through a chat assistant or any MCP client, with diet, allergy, budget and confirmation rules enforced by the server.

Built for India AI Open, Round 2, AI Engineer (Build). This README describes the repository state after commit `833084c` (25 December 2026), including the refreshed dashboard, delivery-address map picker and order-tracking implementation.

**Status: working backend, MCP server and multi-page web app with local tests. The dashboard has a refreshed layout with a Genie search hero, profile-related stats, cuisine shortcuts, personalised suggestions, quick links, popular restaurants and recent orders. The dashboard redesign is committed as `833084c`; its post-redesign browser verification is pending. Group ordering, opt-in preference memory, delivery-address map selection and simulated order tracking are implemented. Authentication includes login, three-step signup, remember-me and logout; the redesigned auth flow still needs dedicated browser verification. A live Groq chat response has been observed, but the complete live verified-menu recommendation flow is not independently validated. Weather and Twilio integrations remain unverified. The project is not deployed.**

Status key: ✅ implemented and checked locally · 🟡 partial or unverified · ❌ not implemented

## Contents

- [Overview](#overview)
- [Feature status](#feature-status)
- [Features in detail](#features-in-detail)
- [Dashboard UI](#dashboard-ui)
- [Delivery map and order tracking](#delivery-map-and-order-tracking)
- [Voice and Twilio](#voice-and-twilio)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [MCP server](#mcp-server)
- [REST API](#rest-api)
- [Data model](#data-model)
- [Security and safety](#security-and-safety)
- [Dataset](#dataset)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Environment variables](#environment-variables)
- [User guide](#user-guide)
- [Testing and evaluation](#testing-and-evaluation)
- [Deployment](#deployment)
- [Limitations and future work](#limitations-and-future-work)
- [AI usage and credits](#ai-usage-and-credits)

## Overview

People using AI assistants should be able to order food from them without the assistant inventing dishes, ignoring an allergy or spending money unasked. Twiggy Genie keeps those rules in the server, so the web chat, the REST API and external MCP clients all go through the same checks.

The flow is: search, add to cart, preview (which issues a short-lived confirmation ID), then place. It covers 120 restaurants and 3,000 dishes across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.

## Feature status

| Feature | Status | Notes |
|---|---|---|
| Signup, login, logout | ✅ | API and web screens |
| Profile, diet, allergens, budget | ✅ | `/api/profile` |
| Delivery addresses | ✅ | Add, list and delete; Leaflet/OpenStreetMap pin picker, draggable marker, saved coordinates and default address |
| Restaurant and dish search, menus | ✅ | REST and MCP |
| Cart, preview, order, cancel | ✅ | |
| Order history and status | ✅ | Status is simulated on a timer |
| Favourites | ✅ | Web app and API |
| Eight MCP tools | ✅ | Tested with the official Python client only |
| Evaluator token | ✅ | |
| Genie, rule-based | 🟡 | Default; understands a few English phrases |
| Genie, LLM agent | 🟡 | Groq free tier only (token streaming), always through `/mcp`; `place_order` is never given to the model. Tested against a local stub only. **Live Groq verification pending** |
| Hindi and Hinglish | 🟡 | Rules mode: dish names (spelling variants, Devanagari for common words), quantities, add/remove/replace, budget, time, spice, restrictions with consent, tracking, cancel, address. 35 scripted cases pass; I wrote both cases and fixes, so it is not a held-out test. LLM mode unverified |
| Tool traces | 🟡 | Real tool calls in LLM mode; fixed labels in rules mode |
| Web interface | ✅ | Dashboard, Genie, Explore, dishes, restaurants, favourites, cart, checkout, orders and tracking, bills, notifications, support, profile, diet and allergens, addresses, settings, login and signup. Core browser smoke test passed; redesigned dashboard and auth flow need fresh browser verification |
| Bills, notifications, support | 🟡 | Bills show checkout totals (no online payment). Notifications are in-app order statuses only. Support stores messages with no replies |
| Streaming | 🟡 | `/api/chat/stream`: tool events always; token-by-token text with Groq (tested on a stub). Rules mode sends the final reply only |
| Voice input and read-aloud | 🟡 | Browser speech APIs; implemented, not verified with a real microphone or in Hindi |
| Group ordering | ✅ | Shared link, join, own items, per-person totals, organizer preview and placement. Checked by API tests and a browser smoke test |
| Contextual suggestions | 🟡 | Time of day and manual city (tested); weather by city or browser location, cached 10 min, falls back silently. **Live weather verification pending** |
| Preference memory | ✅ | Off by default; saved only after explicit Save; deletable; affects suggestion ordering |
| Order tracking map | ✅ | Restaurant and saved delivery coordinates, simulated rider marker, map endpoint and authenticated SSE endpoint; frontend status refreshes every 5 seconds. Not live GPS |
| Twilio SMS, WhatsApp, calls | 🟡 | Opt-in, retries, duplicate guard, signed webhooks, STOP handling; tested on a local stub. **Live delivery verification pending** |
| Food images | ✅ | Central `data/images.json`, fallbacks; no real photos supplied |
| PostgreSQL, Vercel | ❌ | Not built; see Deployment |

## Features in detail

### Dashboard UI

The dashboard is the app's home page and provides shortcuts into the main food-ordering workflows.

- **Genie search:** enter a natural-language food request and continue in Genie AI.
- **Profile context:** shows the greeting, delivery-city/address context and dietary preference information.
- **Quick stats:** displays account-related counts such as orders, saved addresses and available restaurants.
- **Cuisine shortcuts:** opens food discovery filtered by cuisine.
- **Made for your mood:** renders contextual dish suggestions from the existing suggestions API.
- **Your shortcuts:** links to group ordering, preference memory and favourites.
- **Popular near you:** highlights open, highly rated restaurants.
- **Recent orders:** links to recent order details and order history.

The dashboard uses the existing backend APIs and page routes; this UI refresh does not change checkout or order-confirmation rules. The redesign is committed in `833084c`. A fresh browser verification of the redesigned dashboard is still pending.

### Accounts and profile
- **Use:** `POST /api/signup` or `/api/login` returns a Bearer token. `PUT /api/profile` changes `diet`, `allergens`, `city`, `budget` (null clears it, and also clears a chat budget) or `name`.
- **Backend:** passwords are hashed with scrypt and a random salt. Only a SHA-256 hash of each token is stored. Tokens last 7 days.
- **Rules:** password of 8 or more characters; diet is `veg`, `nonveg`, `jain` or `eggetarian`; unknown allergens are rejected. Logging in again replaces the previous token.

### Addresses and favourites
- **Use:** open Settings → Addresses, enter an address label and select its location on the map. Click the map to place a pin; drag the marker to adjust it. Save the address to persist its label and coordinates. The first saved address, or an address submitted with `default: true`, becomes the profile's default delivery location. Favourite a dish by ID.
- **Map:** Leaflet renders the map using OpenStreetMap tiles. The picker stores latitude and longitude; it does not perform reverse geocoding or automatically convert a pin into a postal address.
- **Rules:** the API validates latitude and longitude ranges. Addresses can be listed and deleted; editing an existing address is not currently exposed.

### Search and menus
- **Use:** filter dishes by name, cuisine, price, ETA, rating or restaurant; filter restaurants by name, cuisine or rating.
- **Backend:** dish lists are filtered by the user's diet and allergens. Dish search also applies city, open status and budget.
- **Note:** `GET /api/restaurants` can list closed restaurants (check `is_open`), and a restaurant's menu can be viewed from another city. Neither can be ordered from.

### Cart and orders
- **Use:** add dishes, preview, then place with the confirmation ID.
- **Rules:** one restaurant per cart, 50 units per dish, correct city, open restaurant, diet, allergens and budget. Totals are calculated on the server: subtotal + ₹30 delivery + 5% tax (both assumed values).
- **Status:** `PLACED` → `ACCEPTED` (after 30 s) → `PREPARING` (60 s) → `OUT_FOR_DELIVERY` (180 s) → `DELIVERED` (300 s). Cancellation is allowed only while `PLACED` or `ACCEPTED`.
- **ETA:** longest preparation time plus straight-line distance at about 25 km/h. Without an address, the average location of the city's restaurants is used. It is an estimate.
- **Location snapshot:** when an order is placed, the tracking location data is saved with that order. Later profile/address changes do not rewrite an existing order's snapshot.

### Delivery map and order tracking

- **Address picker:** the Addresses page uses Leaflet and OpenStreetMap. A user can click the map to place a pin and drag the marker to refine the location. The selected latitude and longitude are submitted with the address label; the backend validates coordinate ranges and saves the address. The first address or an explicitly selected default address supplies the profile's delivery coordinates.
- **Order map:** `GET /api/orders/{id}/map` returns the order's saved restaurant and customer locations, tracking source and simulated rider position when the order is out for delivery. The map is based on the order-time location snapshot, not the user's current profile coordinates.
- **Rider marker:** rider movement is simulated for demonstration. It is not a real rider, device location or live GPS feed. The map explicitly identifies this limitation.
- **Status refresh:** the web tracking page refreshes order status and map data every 5 seconds. The backend also exposes an authenticated Server-Sent Events stream at `GET /api/orders/{id}/stream`; the G3 test verifies authentication and event delivery. The current frontend uses polling rather than that SSE stream.
- **Missing location:** older orders without a saved customer-location snapshot cannot show a complete delivery route. The API reports that location data is unavailable rather than inventing a destination.

### Genie chat (`POST /api/chat`)
- **Restriction gate (both modes):** a newly detected allergy or diet is saved only after you reply "yes". An allergy it cannot verify stops chat ordering. A budget such as "under 400" is stored and enforced.
- **Rules mode (no API key):** recognises a few foods (biryani, prawn, fried rice, dosa, pizza, burger, desserts, Chinese), spicy or light, time limits, restaurant names, "make it two", "remove it", "track" and "yes". A new food request replaces the cart.
- **LLM mode (`GROQ_API_KEY` set):** `agent.py` calls Groq's OpenAI-compatible chat API (streaming) and runs tools through `/mcp`, for up to 8 rounds. It keeps recent turns in memory. The model is never given `place_order`; the Yes button places the previewed order. If the model call fails, the reply says nothing was ordered. No paid provider is used or supported.

## Voice and Twilio

**Voice (🟡, verified with a mock speech engine only).** On the Genie page:

- **Language:** English (`en-IN`), Hindi/Devanagari (`hi-IN`) or Hinglish in Roman letters (recognised with the `en-IN` engine). Switch at any time.
- **Speak** uses the browser's speech recognition (Chrome, Edge). Words appear live in the text box and you can edit them. **Nothing is sent until you press Send**, and a message that came from voice is flagged `voice` to the server.
- **A voice command can never confirm an order.** The server refuses any confirmation sent as voice and tells you to tap the Yes button. Diet, allergen, budget and ₹2,000 rules are the same as for typed messages.
- **Read replies aloud** speaks sentences as streamed tokens arrive (when streaming is available), with **Pause**, **Resume**, **Replay** and **Stop all**.
- Messages shown for: listening, permission denied, no speech heard, no microphone, speech service unreachable (network), unsupported language, unsupported browser (typing still works).
- Verified by `tests/voice.py` (16 checks) with a mock engine. Real microphone, real Hindi/Hinglish accuracy and real speech output are **UNVERIFIED**; see `docs/VOICE_TEST_CHECKLIST.md`.

## Twilio, weather, Groq and images (this pass)

Configure these in the server environment or your local `.env` file. There is no tracked `.env.example`; `.env` is ignored by Git and must never be committed. The browser never receives these secrets.

- **Groq:** `GROQ_API_KEY`, optional `GROQ_MODEL`. Chat streams tokens and tool calls from Groq's OpenAI-compatible API. A short transient HTTP 429 response is retried once; permanent quota errors are not retried. A live chat response has been observed, but the complete live menu-verification and recommendation flow still needs end-to-end validation.
- **Weather:** `WEATHER_API_KEY` (OpenWeather). Dashboard suggestions use the profile city, a city you pick, or browser location (`/api/suggestions?lat=&lon=`). Hot, cold or rainy weather re-orders suggestions and is shown as the reason. Failure or no key shows normal suggestions.
- **Twilio:** `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`, `TWILIO_WHATSAPP_NUMBER`, `PUBLIC_BASE_URL`. Users opt in on the Notifications page (phone in +country format and consent). Messages go out on order placed, accepted, preparing, out for delivery, delivered and cancelled (calls only for the last two delivery steps). In the Twilio console set the status callback to `<PUBLIC_BASE_URL>/webhooks/twilio/status` and the inbound webhook to `<PUBLIC_BASE_URL>/webhooks/twilio/inbound`. "Accepted by Twilio" is not "delivered"; delivery shows only after the status callback. Replying STOP opts the number out.
- **Images:** edit `data/images.json` and replace `REPLACE_WITH_IMAGE_URL` for any dish or restaurant key with an https URL or a `/path`. Run `python scripts/gen_images.py` to add keys for new dishes. Anything unset shows a generated placeholder.

Voice, as described above, is unchanged this pass.

## Architecture

```mermaid
flowchart LR
  UI["Web page (index.html)"] -->|REST| APP
  API["REST clients"] -->|REST| APP
  EXT["MCP clients"] -->|"Streamable HTTP /mcp"| APP
  APP["app.py: auth, guardrails, commerce, MCP tools"] --> DB[("SQLite")]
  APP -->|"chat, if GROQ_API_KEY set"| AG["agent.py"]
  AG -->|MCP client| APP
  AG -->|HTTPS| LLM["Groq API"]
  DATA["data/*.json"] -->|import at startup| DB
  TESTS["tests/"] --> APP
```

```mermaid
flowchart TD
  A["Add to cart"] --> B{"City, open, diet, allergen, budget OK?"}
  B -- No --> X["Error"]
  B -- Yes --> C["Preview: confirmation ID, 5 minutes"]
  C --> D["Place order"]
  D --> E{"ID valid, unused, cart and profile unchanged?"}
  E -- No --> X
  E -- Yes --> F{"Total above 2000?"}
  F -- No --> G["Order PLACED"]
  F -- Yes --> H{"Approved with password?"}
  H -- No --> X
  H -- Yes --> G
```

Calling `place_order` needs only a valid ID. Whether a human saw the preview is up to the client, except above ₹2,000.

## Technology stack

Versions are those resolved in a fresh local install; `requirements.txt` does not pin them exactly.

| Area | Technology |
|---|---|
| Language | Python (tested on 3.12; 3.10+ syntax) |
| Server | Starlette 1.11.2, Uvicorn 0.58.0 |
| MCP | `mcp` 1.30.0 (`mcp>=1.10,<2`), FastMCP, Streamable HTTP, stateless, JSON responses |
| Validation | MCP input schemas (Pydantic 2.14.4) and checks in `app.py` |
| Database | SQLite via `sqlite3`; no ORM |
| Frontend | One HTML file, plain JavaScript and CSS, hash routes; no build step |
| LLM | Groq chat-completions API over `httpx`; default model `llama-3.3-70b-versatile` (unverified) |
| Tests | Plain Python scripts; optional Playwright for the browser test |
| Container | Dockerfile on `python:3.12-slim` (not built or tested) |

## MCP server

- **Endpoint:** `http://<host>:8000/mcp`
- **Auth:** `Authorization: Bearer <token>` on every request; otherwise HTTP 401.

| Tool | Parameters (default) | Returns |
|---|---|---|
| `search_restaurants` | `cuisine`, `min_rating` (0 to 5), `max_price_band` (1 to 4), `max_eta` (minutes), `city` (default: profile city), `max_price` (₹ incl. fees), `query` (dish name) | `restaurants`: open ones with a suitable dish |
| `get_menu` | `restaurant_id` | `restaurant`, `dishes` safe for your profile |
| `add_to_cart` | `dish_id`, `quantity` (1; 0 removes) | Cart |
| `view_cart` | none | `items`, `subtotal`, `delivery_fee`, `tax`, `total`, `estimated_eta_minutes` |
| `preview_order` | none | Cart plus `confirmation_id`, `expires_in_seconds`, `requires_high_value_confirmation` |
| `place_order` | `confirmation_id` | `order_id`, `status`, `order` |
| `track_order` | `order_id` | `order_id`, `status`, `order` |
| `cancel_order` | `order_id` | Same, with `CANCELLED` |

Inputs have length and range limits and every output has a typed schema (`SearchOut`, `MenuOut`, `CartOut`, `PreviewOut`, `OrderOut` in `app.py`; extra fields are allowed). Failures are returned as MCP tool errors. Orders above ₹2,000 also need [`/api/approve`](#rest-api).

### Client setup

Get a token first (see [REST API](#rest-api)). **These client configurations have not been tested with this server.**

Cursor, `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "url": "http://localhost:8000/mcp",
      "headers": { "Authorization": "Bearer YOUR_TOKEN" }
    }
  }
}
```

Claude Desktop, `claude_desktop_config.json`, using the third-party [`mcp-remote`](https://github.com/geelen/mcp-remote) bridge (needs Node.js):

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "command": "npx",
      "args": ["mcp-remote", "http://localhost:8000/mcp", "--header", "Authorization:${AUTH_HEADER}"],
      "env": { "AUTH_HEADER": "Bearer YOUR_TOKEN" }
    }
  }
}
```

## REST API

Bodies are JSON. "Auth" means `Authorization: Bearer <token>`. Errors are `{"error": "..."}`: 400 for invalid input or a broken rule, 401 for a missing or expired token, 429 for rate limiting.

### Public

| Method and route | Purpose | Request | Response |
|---|---|---|---|
| `GET /` | Web page | | HTML |
| `GET /health` | Health check | | `{"ok":true,"restaurants":120,"dishes":3000}` |
| `POST /api/eval/token` | New evaluator user | see below | `{"token":"..."}` |
| `POST /api/signup` | Create account | `{"email","password","diet?","allergens?","city?","budget?"}` | `{"token":"..."}` |
| `POST /api/login` | Sign in | `{"email","password"}` | `{"token":"..."}` |

Evaluator token:

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bangalore","budget":500}'
# {"token":"<random token>"}
```

`diet` and `city` are required; `allergens` and `budget` are optional. "Bangalore" is accepted as Bengaluru. No address is needed. A missing field returns, for example, `{"error":"'city'"}`.

### Authenticated

| Method and route | Purpose | Request | Response (abridged) |
|---|---|---|---|
| `GET /api/profile` | Read profile | | `{"diet":"veg","allergens":[],"city":"Mumbai","budget":null,...}` |
| `PUT /api/profile` | Update | `{"budget":2000}` | Updated profile |
| `GET /api/addresses` | List | | `[{"id","label","lat","lng"}]` |
| `POST /api/addresses` | Add | `{"label":"Home","lat":19.07,"lng":72.87,"default?":true}` | Address list |
| `DELETE /api/addresses/{id}` | Delete | | Address list |
| `GET /api/favourites` | List | | `["D2727"]` |
| `PUT /api/favourites/{id}` | Add dish | | Favourite IDs |
| `DELETE /api/favourites/{id}` | Remove | | Favourite IDs |
| `GET /api/restaurants` | List | `?q=&cuisine=&min_rating=4` | `[{"id","name","city","cuisine","rating","is_open","price_band"}]` |
| `GET /api/restaurants/{id}` | Detail and menu | | `{"restaurant":{},"dishes":[]}` |
| `GET /api/dishes/{id}` | One dish, with `blocked` if your profile excludes it | | Dish, restaurant, `blocked` |
| `GET /api/suggestions` | Time-of-day picks | | `{"meal","hour_ist","weather":{"available":false,"reason"},"dishes":[]}` |
| `GET /api/support` | Your messages | | `[{"id","message","at"}]` |
| `POST /api/support` | Send a message | `{"message":"..."}` | Your messages |
| `GET /api/dishes` | Search | `?q=paneer&max_price=400&max_eta=30&min_rating=&cuisine=&restaurant_id=` | Up to 50 dishes |
| `GET /api/cart` | View | | `{"items":[],"total":0}` when empty |
| `POST /api/cart` | Add, or set quantity | `{"dish_id":"D2727","quantity":2,"set?":true}` | Cart with totals |
| `DELETE /api/cart` | Clear | | Empty cart |
| `POST /api/checkout/preview` | Preview | | Cart plus `confirmation_id` |
| `POST /api/approve` | Password approval above ₹2,000 | `{"confirmation_id","password"}` | `{"approved":true}` |
| `POST /api/orders` | Place | `{"confirmation_id":"..."}` | `{"order_id":"O...","status":"PLACED","order":{}}` |
| `GET /api/orders` | History | | List of orders |
| `GET /api/orders/{id}` | Status and detail | | One order |
| `POST /api/orders/{id}/cancel` | Cancel | | Order with `CANCELLED` |
| `GET /api/orders/{id}/map` | Order tracking map data | | Saved restaurant/customer locations, simulated rider position when applicable, `source`, `is_live_gps` |
| `GET /api/orders/{id}/stream` | Authenticated order-status SSE stream | | `text/event-stream` status events |
| `POST /api/chat/stream` | Streamed chat | `{"text":"..."}` | `text/event-stream` of `{type: tool, tool_result, text, done, error}` events |
| `GET/PUT/DELETE /api/memory` | View, save, delete preferences and see suggestions learned from orders | `{"enabled","cuisines","spice","restaurants"}` | `{"memory","learned","note"}` |
| `GET /api/usual-orders` | Read-only usual-order suggestions from past orders (needs preference memory on). REST only, so the MCP server exposes exactly the eight required tools | | `{...}` |
| `POST /api/groups` | Create group order | `{"budget?","hours?"}` | `{"id","link"}` |
| `GET /api/groups/{id}` | View (members only) | | Members, items by person, combined totals, order |
| `POST /api/groups/{id}/join` | Join | | Group view |
| `POST /api/groups/{id}/items` | Add or set your own item | `{"dish_id","quantity","set?"}` | Group view |
| `DELETE /api/groups/{id}/members/{idx}` | Leave, or organizer removes | | Group view |
| `POST /api/groups/{id}/preview` | Organizer locks and previews | | Group view plus `confirmation_id` |
| `POST /api/groups/{id}/reopen` | Organizer unlocks | | Group view |
| `POST /api/groups/{id}/place` | Organizer places | `{"confirmation_id"}` | Order |
| `POST /api/chat` | Talk to Genie | `{"text":"spicy dinner under 400"}` | `{"reply","tools","preview?","mode?"}` |
| `POST /api/logout` | Revoke token | | `{"ok":true}` |

Common errors: `Invalid, expired or used confirmation ID`, `Cart or profile changed; preview again`, `Restaurant is closed`, `Total ... exceeds budget ...`, `Order not found`.

## Data model

Records are mostly JSON in a column. There are primary keys, unique `token` and `email`, and no foreign keys or extra indexes. The links below are enforced by application code.

```mermaid
erDiagram
  rest ||--o{ dish : "has"
  user ||--o{ cart : "owns"
  dish ||--o{ cart : "appears in"
  user ||--o{ conf : "previews"
  user ||--o{ ord : "places"
  rest {
    text id PK
    json j
  }
  dish {
    text id PK
    text rid
    json j
  }
  user {
    int id PK
    text token UK
    text email UK
    text pw
    json j
    real texp
  }
  cart {
    int uid PK
    text did PK
    int qty
  }
  conf {
    text id PK
    int uid
    text hash
    int total
    real exp
    int used
  }
  ord {
    text id PK
    int uid
    json j
    real at
    int cancelled
  }
```

`user.j` holds the profile, addresses, favourites and chat budget. Order lines are stored inside `ord.j`. Chat proposals, holds, password approvals and LLM history are in memory and lost on restart. Schema creation runs at startup; there are no migration files.

## Security and safety

| Control | How it works |
|---|---|
| User isolation | Cart, confirmation and order queries filter by user ID |
| Diet | Veg gets `veg` only; Jain needs `veg` and `jain_friendly`; eggetarian gets `veg` and `egg` |
| Allergens | Matching dishes are excluded in menus, search, cart, preview and placement. A dish whose `allergens` field is missing, malformed or has an unknown label is treated as unsafe for allergic users. An empty list is the dataset's explicit "no allergens" (875 of 3,000 dishes) and is safe. As a cross-check, a dish name that implies a declared allergen (for example "Peanut Chikki", "Prawn Masala") is blocked even if its field omits it |
| Confirmation | Random ID, 5 minutes, bound to user, cart and profile, single use; a new preview or cart change cancels older ones |
| Above ₹2,000 | Account password approval. Evaluator-token users have no password, so they cannot order above ₹2,000 |
| Prompt injection | Restaurant descriptions are not returned by any tool or route, or sent to the model |
| Headers and CORS | Responses carry `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy` and a Content-Security-Policy; cross-origin requests are allowed only for origins in `CORS_ORIGINS` |
| DNS rebinding | Enabled when `ALLOWED_HOSTS` is set (comma-separated hosts); off otherwise |
| Chat and approval limits | 60 chat messages and 10 approval attempts a minute per user |
| Rate limit | 300 requests a minute per IP on signup, login and evaluator token only |
| Secrets | `GROQ_API_KEY` and Twilio/weather keys are read from the server environment only |

Not in place: rate limit on `/api/approve`, `/api/chat` and MCP traffic, HTTPS (provide it at the host or proxy), and DNS-rebinding protection unless `ALLOWED_HOSTS` is set. There are no webhooks, so no webhook validation.

**Chat allergy detection is keyword matching and can miss phrasings.** Set allergies in the profile; do not rely on chat for a real allergy.

## Dataset

The official competition dataset (`data/DATASET.md`, v1):

- `restaurants.json`: 120 restaurants, 20 in each of six cities, 9 closed.
- `dishes.json`: 3,000 dishes, 25 per restaurant, with `veg_type`, `jain_friendly`, `spice_level`, `allergens`, `price`, `prep_minutes`, `rating`.
- `intents.json`: 40 sample requests with expected behaviour.

The JSON files are upserted at every start, keeping original IDs. Eight restaurant descriptions contain injected instructions; all are treated as untrusted. `DATASET.md` also mentions CSV versions, which are not included. It states no redistribution licence, so check before publishing.

## Project structure

```text
.
├── app.py              Server: database, rules, MCP tools, REST, rule-based Genie
├── agent.py            LLM agent (Groq)
├── notify.py           Twilio notifications
├── scripts/gen_images.py
├── render.yaml
├── data/images.json    Image URL mapping (edit this)
├── index.html          Web app (all pages)
├── data/
│   ├── DATASET.md
│   ├── dishes.json
│   ├── intents.json
│   └── restaurants.json
├── tests/
│   ├── integrations.py Groq/Twilio stubs, weather, images
│   ├── hinglish.py     35 Hinglish/voice conversation checks
│   ├── group.py        Group-order permission tests
│   ├── api.py          REST flow, suggestions, headers and agent loop
│   ├── ui.py           Browser smoke test (optional, Playwright)
│   ├── run.py          MCP security checks and 40 intents
│   └── safety.py       Restriction and confirmation checks
├── eval_results.json   Output of an earlier tests/run.py
├── requirements.txt
├── Dockerfile
├── (local .env is ignored by Git; create it yourself)
├── .gitignore
├── ARCHITECTURE.md
├── PROJECT_STATUS.md
└── README.md
```


## Setup

Requirements: Python 3.10 or newer and `pip`. The frontend is served by the Python application; there is no separate frontend build or MCP process.

```bash
git clone https://github.com/Vikas-tiwari-dot/Twiggy.git twiggy-genie
cd twiggy-genie
python3 -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                 # creates twiggy.db, loads data, serves port 8000
```

Open `http://localhost:8000`. To start with an empty database, stop the server and delete `twiggy.db`.

## Environment variables

Export these in the shell or host settings. **`.env` files are not loaded automatically.** All are optional.

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8000` | Listening port |
| `LOG_LEVEL` | `INFO` | JSON event logs on stderr: `order_placed`, `order_rejected`, `auth_failed`, `approve_failed`, `rate_limited` (no tokens or passwords) |
| `DB_PATH` | `twiggy.db` beside `app.py` | SQLite file |
| `GROQ_API_KEY` | unset | Groq key; preferred provider | 
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model |
| `PUBLIC_BASE_URL` | unset | Public URL, needed for Twilio signatures |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`, `TWILIO_WHATSAPP_NUMBER` | unset | Twilio; empty disables messaging |
| `WEATHER_API_KEY` | unset | OpenWeather key for weather-aware suggestions (unverified) |
| `ALLOWED_HOSTS` | unset | Comma-separated hosts; turns on DNS-rebinding protection |
| `CORS_ORIGINS` | unset | Comma-separated allowed browser origins |

```bash
export GROQ_API_KEY=your-key-here
python app.py
```

There are no database server, Twilio, webhook or session variables.

## User guide

Open the app, then use the top navigation.

| Task | How |
|---|---|
| Create an account | Sign up with email, password, diet and city (sessions last 7 days) |
| Set diet, allergens, budget | Settings → Diet and allergens |
| Add addresses | Settings → Addresses |
| Find restaurants and dishes | Restaurants, Explore Food, or the search box |
| Order by text or voice | Genie AI; type or press Speak, edit, Send, then press Yes on the preview |
| Edit the cart | Cart page or the Genie side panel (+, −, Clear) |
| Preview and place | Cart → Checkout → Place order |
| Order above ₹2,000 | At Checkout, enter your password and press Approve first |
| Track or cancel | Order History → the order (refreshes every 5 s; cancel while placed or accepted) |
| Favourites, bills, notifications, support | Their pages |
| Group order | Dashboard or Settings → Group order → create, copy the link, friends open it and press Join, everyone adds items, the organizer presses Preview and lock, then Place |
| Preference memory | Settings → Preference memory |

Newly detected allergies or diets in chat are saved only after you answer Yes. Evaluator-token users can use the API but cannot log in on the page.

## Testing and evaluation

`tests/api.py` and `tests/run.py` need the server running, and **must use the same `DB_PATH` as the server**.

```bash
python tests/safety.py        # own temporary database, no server needed

python app.py                 # terminal 1
python tests/api.py           # terminal 2
python tests/group.py         # terminal 2
python tests/hinglish.py      # terminal 2
python tests/hinglish_heldout.py
python tests/core.py
python tests/weather.py       # no server needed; local weather stub
python3 tests/voice.py        # Playwright; mock speech engine
python tests/integrations.py  # terminal 2; local stubs for Groq and Twilio
python tests/run.py           # terminal 2; rewrites eval_results.json
pip install playwright && playwright install chromium   # optional
python tests/ui.py            # browser smoke test
```

Results on a fresh extraction, 22 December 2026, without an LLM key:

| Suite | Result |
|---|---|
| `safety.py` | 24/24 |
| `api.py` (REST, suggestions, headers, memory, streaming, scripted agent loop) | 18/18 |
| `group.py` | 15/15 |
| `core.py` (concurrent place once, no lost cart updates, lifecycle, isolation, token expiry, logout, profile persistence, evaluator-token validation, server-side prices) | 10/10 |
| `hinglish.py` (development set) | 35/35 |
| `hinglish_heldout.py` (34 cases; see below) | first run 27/34, after fixes 34/34 |
| `weather.py` (success, cache, timeout, invalid key, stale cache, too-old cache, bad location, no key; local stub) | 11/11 |
| `integrations.py` (Groq and Twilio stubs, weather, images) | 24/24 |
| `voice.py` (mock speech engine in a real browser) | 16/16 |
| `scenarios.py` (competition-style end-to-end scenarios through the official MCP client: happy path, allergen, Jain, veg, eggetarian, budget, closed restaurant, closes after preview, ₹2,000, expired and reused ID, profile change, cross-city, 8 injected records, invalid arguments, auth/isolation/typed schemas) | 17/17 |
| `run.py` MCP security checks | 13/13 |
| `run.py` sample intents | 32/40 |
| `auth_ui.py` (sign-in and three-step sign-up page, validation, loading, remember-me, protected routes) | 23/23 |
| `ui.py` | passed |

Held-out Hinglish: the 34 cases were written after the development set and run once before tuning: **27/34 (79%)**. One of the 7 failures was a bad test (no desserts exist in Mumbai); six were real gaps (negated dishes such as "dosa nahi, idli chahiye", "250 mein", "make it 2", a budget lowered after the cart was built, "bina mirchi", "allergy kuch nahi hai"). They were fixed afterwards, so the 34/34 is **no longer independent**. The failure details stay in git history.

How to read the 32/40:

- It measures **rule-based mode**, using this project's simplified checks, not official scoring.
- 13 of the passes end with an empty cart (clarifications or refusals).
- Failures: intents 5, 6, 13, 15, 20, 27, 29 and 34, where nothing was offered. Intent 5 therefore never reached the ₹2,000 check.
- Average latency was about 0.05 s locally with no model. Cost is a fixed 0, and "tools" counts labels rather than real calls.

No coverage measurement, lint or type check was run. Browser smoke, auth-flow and voice-UI tests are included.

## Deployment

**Nothing has been deployed. Docker is untested, and the PostgreSQL option is missing.**

- **Render:** `render.yaml` is a Blueprint (start `python app.py`, health check `/health`, `/data` disk for SQLite via `DB_PATH`). Persistent disks need a paid instance. Set the secret variables in the dashboard, then set `PUBLIC_BASE_URL` to the service URL. Untested.
- **Neon/PostgreSQL:** not supported. The code uses SQLite SQL (`insert or replace`, `instr`, `begin immediate`). A port plus migrations is still to do, so do not set a Neon URL.
- **Vercel:** not suitable as is. The app is one long-running Python server that serves the pages, `/mcp` and streaming, and keeps state in memory. Host it all on Render. The page and API share one origin, so no API URL setting is needed; `CORS_ORIGINS` is only for a separately hosted front end.
- **Docker:** `docker build -t twiggy-genie . && docker run -p 8000:8000 -e DB_PATH=/data/twiggy.db -v twiggy-data:/data twiggy-genie` (not run here).
- Run one instance. After deploying, check `/health`, sign in, and connect an MCP client to `/mcp`.

## Limitations and future work

Known problems and limitations:

- Chat restriction detection is keyword matching and can miss phrasings.
- If chat detects an allergen the menu cannot verify, it temporarily holds chat ordering. Updating the allergen field in the profile clears that hold. The regular diet and allergen validation rules still apply across chat, REST and MCP.
- Evaluator users cannot place orders above ₹2,000, which may conflict with an evaluator flow that expects it.
Preference memory is opt-in and implemented; Twilio integration code exists but live delivery is unverified.
- Order tracking is simulated, not live GPS. The frontend polls every 5 seconds; the backend SSE endpoint is available but is not currently used by the frontend.
- Map tiles and Leaflet assets depend on external OpenStreetMap and unpkg services and an internet connection. The map pin is not reverse-geocoded into a postal address.
- Existing orders without a saved customer-location snapshot cannot display a complete delivery route. New order snapshots are not retroactively changed when a profile address changes.
- SQLite on one instance; no PostgreSQL or migrations. State such as chat proposals, approvals and LLM history is in memory.

Pending verification: live Groq, live weather, live Twilio messages and calls, voice with a real microphone, Claude Desktop, Cursor and MCP Inspector connections, and the Docker build.

Future work: frontend integration with the existing SSE stream, real delivery-provider/GPS integration if available, live verification of Groq/weather/Twilio, PostgreSQL with migrations, production deployment and broader automated browser coverage.

## AI usage and credits

The code and documentation were written with AI assistance (Claude Sonnet 5.5). Dataset: India AI Open Round 2 organisers. Libraries: Model Context.


<!-- M6-V2-EVALUATION-2026-12-25 -->

## M6 evaluation update — 25 December 2026

A second local evaluation run was performed using `tests/m6_eval_v2.py`.
Its machine-readable output is saved separately as `m6_eval_v2_results.json`.

### Latest V2 results

| Metric | Result |
|---|---:|
| Functional scenarios passed | 0/25 |
| Safety scenarios passed | 4/4 |
| Total scenarios passed | 4/29 |
| Overall pass rate | 13.8% |
| Execution mode | LLM mode selected for the functional scenarios |

The 25 functional scenarios did not produce a valid functional assessment: the configured Groq-backed LLM path returned a model-unavailable response. The four safety scenarios passed.

### Evaluation limitations

- The functional failures reflect model unavailability during this run; they should not be interpreted as a measured 0% rules-mode functional capability.
- This run does not establish successful live Groq execution or LLM recommendation quality.
- The result is a local evaluation, not a production benchmark.
- It does not establish live voice, Twilio, deployment, or real GPS tracking verification.
- The earlier 29/29 baseline report remains separate and unchanged. The V2 report is an additional evaluation run, not 29 new unique scenarios to add to the baseline scenario count.
