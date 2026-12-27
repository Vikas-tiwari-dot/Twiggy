# Twiggy Genie

AI-powered food discovery and ordering assistant for India. Twiggy Genie combines a conversational food assistant, restaurant and dish discovery, dietary and allergen guardrails, cart and checkout workflows, group ordering, order tracking, and an MCP server.

The application is designed around one important rule: an AI assistant may help prepare an order, but it must not silently place one. Users review an order preview and explicitly confirm before placement.

## Project status

| Area | Current status |
|---|---|
| Python backend and REST API | Implemented |
| Web application | Implemented |
| Dashboard and navigation redesign | Implemented |
| Genie AI chat | Implemented |
| Groq integration | Implemented; subject to provider availability and free-tier limits |
| Voice input and speech controls | Implemented; browser and device support may vary |
| Restaurant and dish dataset | 120 restaurants and 3,000 dishes |
| Cart, checkout and order confirmation | Implemented |
| Cash on Delivery | Implemented |
| Online UPI/card payments | Not enabled |
| Group ordering | Implemented |
| Profile, addresses and favourites | Implemented |
| Bills, notifications and support pages | Implemented |
| Order tracking | Simulated tracking; not live GPS |
| MCP server | Implemented |
| Automated tests | Local test suites available; see Testing |
| GitHub | Latest changes pushed to `main` |
| Production deployment | Live — Vercel frontend + Render backend |

The application is deployed with a Vercel-hosted frontend and a Render-hosted Python backend. Live deployment URLs and known operational limitations are documented below.

## Contents

- [Overview](#overview)
- [Features](#features)
- [Genie AI](#genie-ai)
- [Voice interaction](#voice-interaction)
- [Food discovery and ordering](#food-discovery-and-ordering)
- [Payments](#payments)
- [Group ordering](#group-ordering)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [MCP server](#mcp-server)
- [REST API](#rest-api)
- [Dataset](#dataset)
- [Security and safety](#security-and-safety)
- [Project structure](#project-structure)
- [Local setup](#local-setup)
- [Environment configuration](#environment-configuration)
- [Testing](#testing)
- [Deployment](#deployment)
- [Known limitations](#known-limitations)
- [Future improvements](#future-improvements)

## Overview

Food ordering through conversational AI introduces several practical challenges:

- Recommendations must match the user's dietary preferences.
- Allergens must not be ignored.
- Prices and delivery estimates must be grounded in available data.
- An assistant must not claim that an order was placed when it failed.
- Users must explicitly approve an order before money is committed.

Twiggy Genie addresses these requirements with a Python backend, a browser-based application, a structured food dataset, server-side validation, and an optional Groq-powered AI agent.

The backend remains responsible for validation and order placement. The LLM assists with understanding requests and selecting relevant tools; it is not trusted to bypass the application's ordering rules.

## Features

### User accounts and profile

- Account signup and login.
- Password-based authentication.
- Profile and delivery-city management.
- Dietary preferences.
- Allergen preferences.
- Budget preferences.
- Logout and session handling.

### Dashboard

- Food discovery and search entry point.
- Genie AI entry point.
- Recommended dishes.
- Cuisine and restaurant discovery.
- Account and order shortcuts.
- Navigation to the application's main sections.

### Food discovery

- Browse restaurants and menus.
- Search dishes.
- Filter by cuisine, rating, price and delivery estimate.
- View dish details.
- View restaurant information.
- Food images with fallback handling.
- Add dishes to favourites.

### Cart and checkout

- Add, remove and update quantities.
- Cart totals calculated by the backend.
- Restaurant and availability checks.
- Dietary and allergen validation.
- Budget enforcement.
- Checkout preview.
- Explicit confirmation before placing an order.
- Order history and cancellation where allowed.

### Additional application pages

- Profile.
- Delivery addresses.
- Favourites.
- Order history.
- Bills.
- Notifications.
- Support.
- Settings.
- Group ordering.
- Genie AI.

## Genie AI

Genie AI allows users to describe food requests in natural language.

Example requests:

- Suggest a healthy meal under ₹300.
- Mujhe paneer dish chahiye.
- Do chicken biryani chahiye.
- Find a restaurant with vegetarian food.
- Show options within my budget.

### AI workflow

1. The user sends a message.
2. The agent interprets the request.
3. The agent can call available restaurant and menu tools.
4. The backend applies the relevant food and profile restrictions.
5. The assistant presents available options.
6. The user can add items and review the cart.
7. The application generates an order preview.
8. The user explicitly confirms the order.

The model is not given unrestricted authority to place orders. Order placement remains a backend-controlled action.

### Groq integration

The optional LLM integration uses Groq's OpenAI-compatible chat API.

Configuration:

- `GROQ_API_KEY`
- `GROQ_MODEL`

The application includes handling for transient rate-limit responses, reduced conversation history and normalization of tool arguments. Provider rate limits and daily quotas still apply. A free API tier does not mean unlimited usage.

If the provider is unavailable, the application must not report a successful order. The user can retry or use supported non-LLM application functionality.

## Voice interaction

The Genie interface includes browser speech functionality.

- English (`en-IN`).
- Hindi (`hi-IN`).
- Hinglish using the supported browser recognition engine.
- Microphone input.
- Editable speech transcript.
- Explicit Send action.
- Read replies aloud.
- Pause, Resume, Replay and Stop controls.

Voice input is not an order confirmation mechanism. Users must use the application's explicit confirmation control to place an order.

Speech recognition and speech synthesis depend on browser, operating system, network and device support. Recognition accuracy can vary, especially for mixed-language speech.

## Food discovery and ordering

### Restaurant and menu data

The application uses a structured dataset containing restaurants and dishes.

The backend supports:

- Restaurant search.
- Menu retrieval.
- Dish search.
- Restaurant availability checks.
- Dietary filtering.
- Allergen filtering.
- Budget and price checks.
- Delivery estimate calculation.

### Cart and confirmation

The server calculates the order total rather than trusting a total submitted by the browser or model.

The checkout flow uses a confirmation identifier associated with the user and the order preview. The confirmation expires and is intended for one-time use. Changes to the cart or relevant profile information require a fresh preview.

### Order status

Order status transitions are simulated for demonstration. They should not be interpreted as live restaurant or delivery-partner updates.

The application also provides order history and cancellation controls subject to the backend's order-state rules.

## Payments

### Cash on Delivery

Cash on Delivery is the currently supported payment method.

The order records payment information such as:

- Payment method: `COD`
- Payment status: `PENDING_COLLECTION`

A pending COD payment must not be described as paid. The application does not automatically mark a COD order as collected.

### Online payments

UPI and card payments are not enabled.

No claim of successful online payment processing should be made. A real online payment integration would require a payment provider, server-side verification, signed callbacks or webhooks, and reliable payment-state handling.

## Group ordering

Group ordering allows multiple participants to contribute items to a shared order.

The workflow includes:

1. Organizer creates a group.
2. Participants join through the group link.
3. Participants add their own items.
4. The group displays participant items and totals.
5. Organizer previews and locks the order.
6. Organizer places the order after confirmation.

The backend controls group membership and organizer permissions.

## Architecture

```mermaid
flowchart TD
    U[User] --> W[Web application]
    W --> API[Starlette REST API]
    API --> DB[(SQLite database)]
    API --> MCP[FastMCP server]
    API --> G[Genie chat]
    G --> A[agent.py]
    A --> L[Groq API]
    A --> MCP
    MCP --> API
    DATA[JSON dataset] --> DB
    API --> N[Optional notification integrations]
```

### Order safety flow

```mermaid
flowchart TD
    A[User request] --> B[Search restaurants and menus]
    B --> C[Backend validates restrictions]
    C --> D[User adds items]
    D --> E[Server generates preview]
    E --> F{Explicit confirmation?}
    F -->|No| G[No order placed]
    F -->|Yes| H[Backend validates confirmation]
    H --> I{All checks pass?}
    I -->|No| J[Return error]
    I -->|Yes| K[Create order]
```

The LLM is an assistant, not the authority for prices, permissions, payment status or order success.

## Technology stack

| Layer | Technology |
|---|---|
| Backend language | Python |
| Web framework | Starlette |
| ASGI server | Uvicorn |
| MCP | FastMCP / MCP Python SDK |
| Database | SQLite |
| Database access | Python `sqlite3` |
| Frontend | HTML, CSS and vanilla JavaScript |
| Navigation | Hash-based client-side routing |
| AI provider | Groq API |
| HTTP client | httpx |
| Maps | Leaflet and OpenStreetMap where configured |
| Voice | Browser speech recognition and speech synthesis APIs |
| Testing | Python test scripts and optional Playwright |

The frontend is served by the Python application. There is no separate frontend build step.

## MCP server

Twiggy Genie exposes its application tools through a Streamable HTTP MCP endpoint.

Default local endpoint:

`http://localhost:8000/mcp`

Authentication uses a bearer token.

The application exposes tools for:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Find restaurants matching search criteria |
| `get_menu` | Retrieve a restaurant menu |
| `add_to_cart` | Add or remove dish quantities |
| `view_cart` | Read cart items and calculated totals |
| `preview_order` | Generate an order preview and confirmation ID |
| `place_order` | Place an order after backend validation |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

The tool layer uses backend validation. External MCP clients must authenticate and provide valid arguments.

## REST API

The following routes describe the main application API. Exact request schemas and response details are defined in `app.py`.

### Public routes

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Web application |
| GET | `/health` | Health check |
| POST | `/api/signup` | Create account |
| POST | `/api/login` | Login |
| POST | `/api/eval/token` | Create evaluator token |

### Authenticated routes

| Method | Endpoint | Purpose |
|---|---|---|
| GET / PUT | `/api/profile` | Read or update profile |
| GET / POST | `/api/addresses` | List or add addresses |
| DELETE | `/api/addresses/{id}` | Delete address |
| GET | `/api/restaurants` | Search restaurants |
| GET | `/api/restaurants/{id}` | Restaurant details and menu |
| GET | `/api/dishes` | Search dishes |
| GET | `/api/dishes/{id}` | Dish details |
| GET / PUT / DELETE | `/api/favourites` | Favourite management |
| GET / POST / DELETE | `/api/cart` | Cart operations |
| POST | `/api/checkout/preview` | Generate checkout preview |
| POST | `/api/approve` | High-value order approval |
| POST | `/api/orders` | Place order |
| GET | `/api/orders` | Order history |
| GET | `/api/orders/{id}` | Order details |
| POST | `/api/orders/{id}/cancel` | Cancel order |
| GET | `/api/orders/{id}/map` | Tracking map data |
| GET | `/api/orders/{id}/stream` | Order status event stream |
| POST | `/api/chat` | Genie chat |
| POST | `/api/chat/stream` | Streamed Genie chat |
| GET / PUT / DELETE | `/api/memory` | Preference memory |
| GET | `/api/suggestions` | Contextual suggestions |
| GET / POST | `/api/support` | Support messages |
| POST | `/api/groups` | Create group order |
| GET | `/api/groups/{id}` | View group |
| POST | `/api/groups/{id}/join` | Join group |
| POST | `/api/groups/{id}/items` | Add group items |
| POST | `/api/groups/{id}/preview` | Preview group order |
| POST | `/api/groups/{id}/place` | Place group order |
| POST | `/api/logout` | Revoke current session |

All authenticated routes require the appropriate bearer token. Refer to the implementation for exact payload requirements and error handling.

## Dataset

The project dataset contains:

| Dataset | Records |
|---|---:|
| Restaurants | 120 |
| Dishes | 3,000 |
| Sample intents | 40 |

The dataset covers six Indian cities:

- Bengaluru
- Mumbai
- Delhi
- Hyderabad
- Chennai
- Pune

Restaurant and dish data include fields used for food discovery and restrictions, such as cuisine, ratings, prices, dietary type, allergens, preparation time and availability.

The dataset is loaded from JSON files in the `data/` directory.

## Security and safety

The backend is responsible for enforcing application rules.

Important controls include:

- Password hashing.
- Authenticated user sessions.
- User-specific cart and order access.
- Server-side price calculation.
- Dietary preference checks.
- Allergen checks.
- Restaurant availability checks.
- Budget validation.
- Expiring and single-use order confirmation identifiers.
- Explicit confirmation before order placement.
- Additional password approval for configured high-value orders.
- No model-authorized direct order placement.

### Important safety limitation

Allergen detection and dataset completeness are not a substitute for restaurant-level food preparation guarantees. Users with serious allergies should verify ingredients and cross-contamination risks directly with the restaurant.

### Secrets

API keys and credentials must remain on the server. Never commit `.env`, API keys, access tokens, passwords or provider credentials to GitHub.

## Project structure

```text
Twiggy/
├── app.py
├── agent.py
├── notify.py
├── index.html
├── requirements.txt
├── Dockerfile
├── render.yaml
├── data/
│   ├── DATASET.md
│   ├── restaurants.json
│   ├── dishes.json
│   ├── intents.json
│   └── images.json
├── scripts/
│   └── gen_images.py
├── tests/
│   ├── api.py
│   ├── core.py
│   ├── group.py
│   ├── hinglish.py
│   ├── hinglish_heldout.py
│   ├── integrations.py
│   ├── safety.py
│   ├── scenarios.py
│   ├── ui.py
│   ├── voice.py
│   └── weather.py
├── docs/
├── ARCHITECTURE.md
├── PROJECT_STATUS.md
└── README.md
```

Some local test and documentation files may vary by repository revision. The repository is the source of truth for the current file list.

## Local setup

### Requirements

- Python 3.10 or newer.
- pip.
- Git.

### Clone the repository

```bash
git clone https://github.com/Vikas-tiwari-dot/Twiggy.git
cd Twiggy
```

### Create a virtual environment

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Start the application

```bash
python app.py
```

Open:

`http://localhost:8000`

Health check:

```bash
curl http://localhost:8000/health
```

The application initializes its SQLite database and loads the dataset according to the backend startup logic.

## Environment configuration

Optional integrations require server-side environment variables.

| Variable | Purpose |
|---|---|
| `PORT` | Server port; defaults to 8000 |
| `DB_PATH` | SQLite database path |
| `GROQ_API_KEY` | Groq API authentication |
| `GROQ_MODEL` | Groq model selection |
| `WEATHER_API_KEY` | Optional weather integration |
| `TWILIO_ACCOUNT_SID` | Optional Twilio account |
| `TWILIO_AUTH_TOKEN` | Optional Twilio authentication |
| `TWILIO_PHONE_NUMBER` | Optional SMS sender |
| `TWILIO_WHATSAPP_NUMBER` | Optional WhatsApp sender |
| `PUBLIC_BASE_URL` | Public application URL for callback validation |
| `ALLOWED_HOSTS` | Optional allowed-host configuration |
| `CORS_ORIGINS` | Optional permitted browser origins |
| `LOG_LEVEL` | Logging level |

Create a local `.env` only if the application or your launch process explicitly loads it. Do not assume that creating the file automatically exports variables into the server process.

Example shell configuration:

```bash
export GROQ_API_KEY="your-key"
export GROQ_MODEL="your-supported-model"
python app.py
```

Do not paste real credentials into source code, README files, screenshots or public issue reports.

## Testing

Tests are maintained as Python scripts. They are not necessarily pytest-discoverable tests, so `pytest` reporting "no tests ran" does not establish that the project's script-based suites failed.

Start the server in one terminal when a test requires a running application. Run the relevant scripts from another terminal using the same database configuration as the server.

Examples:

```bash
python tests/safety.py
python tests/core.py
python tests/api.py
python tests/group.py
python tests/hinglish.py
python tests/hinglish_heldout.py
python tests/scenarios.py
python tests/weather.py
python tests/integrations.py
python tests/voice.py
python tests/ui.py
```

Some tests require optional dependencies, a running local server, browser installation or local service stubs. Check each test's setup before running it.

### Previously recorded test results

The project has recorded local test results including:

| Test suite | Recorded result |
|---|---:|
| Safety | 24/24 |
| Core backend | 10/10 |
| Group ordering | 15/15 |
| Hinglish development cases | 35/35 |
| Hinglish held-out set after fixes | 34/34 |
| Weather stub integration | 11/11 |
| Groq/Twilio stub integration | 24/24 |
| Voice mock-browser tests | 16/16 |
| Scenario tests | 17/17 |
| MCP security checks | 13/13 |
| Auth UI tests | 23/23 |

These are recorded local results, not a claim that every test was rerun against every future commit or a production deployment. Stub-based tests do not establish live provider delivery or live LLM quality.

The held-out Hinglish cases were used during tuning after their initial run; the final 34/34 result should not be represented as an independent untouched benchmark.

## Deployment

Twiggy Genie is deployed using separate frontend and backend services.

| Component | Provider | URL |
|---|---|---|
| Frontend | Vercel | https://twiggy-seven-liart.vercel.app |
| Backend | Render | https://twiggy-vor8.onrender.com |
| Backend health check | Render | https://twiggy-vor8.onrender.com/health |

### Architecture

- Vercel serves the browser-based frontend.
- Render runs the Python Starlette backend and MCP server.
- `vercel.json` defines rewrites that forward `/api/*`, `/mcp`, `/mcp/*`,
  `/health` and `/img/*` requests to the Render backend.
- The frontend can therefore use same-origin application paths while the
  backend runs as a separate service.

### Vercel frontend

The Vercel project is connected to the GitHub repository and deploys from
the `main` branch.

- Production URL: https://twiggy-seven-liart.vercel.app
- Rewrite configuration: `vercel.json`
- Latest deployment configuration commit: `d105468`

### Render backend

The Render web service is connected to the GitHub repository and runs the
Python backend using the repository's Docker configuration.

- Service URL: https://twiggy-vor8.onrender.com
- Health endpoint: `/health`
- Expected health response includes the status and dataset counts.

Configure required secrets in the Render environment dashboard, not in
source code. Depending on enabled integrations, these may include
`GROQ_API_KEY`, `WEATHER_API_KEY`, and other provider credentials.
Set `CORS_ORIGINS` to the frontend origin if direct cross-origin browser
requests are used.

### Deploying future changes

1. Push the intended changes to the GitHub `main` branch.
2. Wait for the Vercel production deployment to finish.
3. Wait for the Render deployment to finish when backend files change.
4. Check the frontend URL and backend `/health` endpoint.
5. Test signup, login, recommendations, cart, checkout and order placement
   after relevant changes.

### Production verification

The deployed frontend and backend have been opened successfully, the backend
health endpoint has returned the expected dataset counts, and the login flow
has been confirmed working.

This confirms deployment and basic application connectivity. It does not
claim that every external integration, persistence guarantee, monitoring
capability or production-scale behavior has been independently verified.

### Hosting considerations

- Render Free services may spin down after inactivity. The first request
  after an idle period can take longer while the service starts.
- The current application uses SQLite. Do not assume its local database
  file provides durable production storage across service restarts or
  redeployments. Use persistent storage or migrate to a managed database
  before relying on durable production data.
- Review the current Vercel and Render plans and limits before scaling.

## Known limitations

- Online UPI and card payments are not enabled.
- COD payment remains pending collection until actual collection is recorded.
- Order tracking is simulated and is not live rider GPS.
- External speech APIs depend on browser and device support.
- Groq usage is subject to free-tier quotas and provider availability.
- Live weather and Twilio integrations require their own credentials and end-to-end verification.
- SQLite is used by the current application. Durable production persistence
  requires persistent storage or a managed database migration.
- Render Free services may spin down after inactivity, causing slower first requests.
- Dataset allergen information may be incomplete and must not be treated as a guarantee of food safety.
- External map assets and tiles require network connectivity.
- Deployment is live, but production-scale reliability and monitoring require further validation.

## Future improvements

- Production monitoring and operational observability.
- Persistent production database with migrations.
- Verified payment gateway integration.
- Real delivery partner and GPS integration.
- More extensive independent multilingual evaluation.
- Live provider integration tests.
- Expanded accessibility and browser testing.
- Improved observability and operational monitoring.

## GitHub

Repository:

https://github.com/Vikas-tiwari-dot/Twiggy

Default branch: `main`

The latest project changes were pushed in commit:

`ead5476` — Complete Twiggy Genie UI, AI voice and reliability improvements

## Credits

Built for the India AI Open Round 2 project.

The project uses open-source libraries and external services as configured by the application. Dataset attribution and redistribution terms should be checked against the competition-provided dataset documentation.
