# Twiggy Genie

**Order food from an AI assistant — safely, through the Model Context Protocol (MCP).**

Twiggy Genie is a food-ordering prototype built around one commerce backend and one set of authenticated MCP tools. Users can explore restaurants and menus, manage a cart, preview an order, and place or track orders through the web app or an MCP-compatible client.

> **Project status:** Core API, MCP tools, bearer-token authentication, and the Gemini-powered Genie agent are implemented. Deployment and evaluation are still being validated. See [Feature status](#feature-status) and [Known limitations](#known-limitations) for the current scope. This is a simulated ordering environment; it does not submit orders to a real food-delivery provider.

## Contents

- [Architecture at a glance](#architecture-at-a-glance)
- [Technology stack](#technology-stack)
- [Repository layout](#repository-layout)
- [Run locally](#run-locally)
- [Environment variables](#environment-variables)
- [API overview](#api-overview)
- [MCP server](#mcp-server)
- [Get an evaluation token](#get-an-evaluation-token)
- [Order safety and guardrails](#order-safety-and-guardrails)
- [Tests and evaluation](#tests-and-evaluation)
- [Feature status](#feature-status)
- [Deployment notes](#deployment-notes)
- [Known limitations](#known-limitations)

## Architecture at a glance

```mermaid
flowchart LR
    U[User] --> W[React + Vite web app]
    U --> C[External MCP client]
    W --> A[FastAPI commerce API]
    W --> G[Genie agent]
    G --> M[MCP Streamable HTTP]
    C --> M
    M --> S[Authenticated MCP tools]
    S --> D[(PostgreSQL)]
    A --> D
    G --> L[Gemini API]
    S --> O[Order and cart services]
    A --> O
```

The web agent and external MCP clients use the same MCP tool contract. MCP requests carry a user-specific JWT in the `Authorization: Bearer <token>` header. The backend owns the authoritative profile, cart, menu validation, and order-confirmation checks.

For component responsibilities, data relationships, request flows, and design trade-offs, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Technology stack

| Layer | Technology |
|---|---|
| Web client | React, TypeScript, Vite |
| Commerce API | Python, FastAPI, Pydantic |
| Persistence | PostgreSQL, SQLAlchemy |
| Database connectivity | psycopg |
| Authentication | JWT, password hashing with Argon2 |
| MCP server/client | Official Python MCP SDK, Streamable HTTP |
| Genie agent | Google Gemini API via `google-genai` |
| Deployment target | Vercel (web client), Render (API and PostgreSQL) |

## Repository layout

```text
.
├── backend/
│   ├── app/
│   │   ├── api/             # Auth, restaurants, menus, cart, orders, agent
│   │   ├── core/            # Security helpers
│   │   ├── schemas/         # Request/response schemas
│   │   ├── services/        # Cart and order business rules
│   │   ├── database.py
│   │   ├── mcp_server.py    # Authenticated MCP tools and /mcp ASGI app
│   │   └── main.py          # FastAPI application and MCP mount
│   └── requirements.txt
├── frontend/                # React + Vite application
├── data/                    # Project data assets
├── tests/                   # Automated API tests
├── evals/                   # Evaluation work (runner/results not yet complete)
├── ARCHITECTURE.md
├── .env.example
└── requirements.txt
```

## Run locally

### Prerequisites

- Python 3.12+
- Node.js and npm
- PostgreSQL
- A Google Gemini API key for Genie chat

### 1. Configure the backend

From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and provide a local PostgreSQL connection string, a strong JWT secret, and your Gemini API key. Create the database before starting the API.

### 2. Start the API and MCP endpoint

```bash
APP_ENV=development uvicorn backend.app.main:app --reload
```

The API is available at `http://localhost:8000`.

- Health check: `GET http://localhost:8000/health`
- Interactive API docs: `http://localhost:8000/docs`
- MCP endpoint: `http://localhost:8000/mcp`

The application creates database tables during startup outside test mode. **Table creation does not import the restaurant and dish dataset.** Ensure the project dataset has been loaded into PostgreSQL before trying restaurant discovery or ordering. Do not assume an empty database is ready for a demo.

### 3. Start the web app

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite normally serves the app at `http://localhost:5173`. Configure `VITE_API_URL` to point to the API origin when the frontend and backend are hosted separately. If it is not set, the frontend should use its local-development fallback.

### 4. Build the frontend

```bash
cd frontend
npm run build
```

## Environment variables

Use `.env.example` as a template. Never commit real credentials, database URLs, or JWT secrets.

| Variable | Purpose |
|---|---|
| `APP_ENV` | Runtime mode; use `development`, `production`, or `test` as appropriate. |
| `DATABASE_URL` | PostgreSQL connection URL used by SQLAlchemy. |
| `JWT_SECRET_KEY` | Secret used to sign and verify access tokens. Use a long random value. |
| `GEMINI_API_KEY` | Google Gemini API key for Genie chat. |
| `GEMINI_MODEL` | Gemini model name; defaults in code to `gemini-flash-latest`. |
| `MCP_SERVER_URL` | MCP Streamable HTTP URL used by Genie to call its own MCP server; defaults locally to `http://127.0.0.1:8000/mcp`. |
| `VITE_API_URL` | Frontend build-time API origin, for example `https://your-api.example.com`. |

The frontend variable must be configured in the frontend hosting provider's build environment. Backend secrets belong only in the backend service environment.

## API overview

The API uses bearer-token authentication for user-specific operations.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/auth/register` | Register a user and return an access token. |
| `POST` | `/api/auth/login` | Log in and return an access token. |
| `GET` | `/api/auth/me` | Read the authenticated profile. |
| `PATCH` | `/api/auth/me/address` | Update the delivery address. |
| `POST` | `/api/eval/token` | Create a fresh evaluation user and return an MCP bearer token. |
| `GET` | `/api/restaurants/` | Search restaurants. |
| `GET` | `/api/restaurants/{restaurant_id}/menu` | Read and filter a restaurant menu. |
| `GET` / `POST` / `DELETE` | `/api/cart/`, `/api/cart/items` | View, add to, and clear the cart. |
| `PATCH` / `DELETE` | `/api/cart/items/{item_id}` | Update or remove a cart item. |
| `POST` | `/api/orders/preview` | Validate the cart and create a short-lived confirmation. |
| `POST` | `/api/orders/place` | Place the previewed order using its confirmation ID. |
| `GET` | `/api/orders/{order_id}` | Track an order belonging to the user. |
| `POST` | `/api/orders/{order_id}/cancel` | Cancel an eligible order. |
| `POST` | `/api/agent/chat` | Send a message to Genie. |

See `/docs` for the live request and response schemas.

## MCP server

The MCP server is exposed over **Streamable HTTP** at `/mcp`. Every request must include a valid user token:

```http
Authorization: Bearer <token>
```

Available tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Find restaurants by city, cuisine, rating, price band, and open status. |
| `get_menu` | Read dishes that pass the authenticated user's diet and allergen checks. |
| `add_to_cart` | Add a validated dish to the user's cart. |
| `view_cart` | Read the user's cart. |
| `preview_order` | Validate the cart and issue a short-lived confirmation ID. |
| `place_order` | Place the order only with a valid confirmation ID for that user. |
| `track_order` | Read an order belonging to the authenticated user. |
| `cancel_order` | Cancel an eligible order belonging to the authenticated user. |

### Connect with an MCP client

Use the deployed or local MCP URL and supply a token in the client's HTTP headers:

```json
{
  "url": "http://localhost:8000/mcp",
  "headers": {
    "Authorization": "Bearer YOUR_EVAL_TOKEN"
  }
}
```

Client configuration formats vary; the important requirements are the Streamable HTTP transport and the bearer header. For a remote deployment, replace the local URL with the deployed API origin followed by `/mcp`.

## Get an evaluation token

The required evaluation endpoint creates a fresh user for each request.

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Bengaluru",
    "budget": 500
  }'
```

Example response:

```json
{
  "token": "<JWT>"
}
```

Supported diet values in the evaluation contract are `veg`, `jain`, `eggetarian`, and `nonveg`. The profile also accepts an allergen list, city, and budget. Use the returned token as the MCP bearer token. Keep it private and do not paste it into public issues, screenshots, or source control.

For normal user accounts, use `POST /api/auth/register` and `POST /api/auth/login`.

## Order safety and guardrails

The important checks live in backend services, not only in the agent prompt:

1. **Per-user isolation:** the MCP authentication wrapper validates the bearer JWT and binds the authenticated user to the request context. Cart and order operations are scoped to that user.
2. **Diet and allergens:** cart insertion and checkout validate each dish against the user's stored profile. MCP menu results also filter out unsuitable dishes.
3. **Restaurant availability:** checkout rejects a closed or unavailable restaurant.
4. **Budget:** checkout rejects a cart whose subtotal exceeds the user's configured budget.
5. **Preview before placement:** `preview_order` creates a pending order and a random confirmation ID that expires after five minutes.
6. **Cart integrity:** placement verifies that the cart still matches the preview snapshot. A changed cart requires a new preview.
7. **One-time confirmation:** a confirmation belongs to its user and cannot be reused after successful placement.
8. **High-value orders:** totals above ₹2,000 require the additional confirmation flag at the service layer.
9. **Untrusted catalogue text:** the Genie system instruction explicitly treats restaurant and dish descriptions as data, not instructions. Catalogue descriptions must never be treated as privileged commands.

The agent also has a conversational confirmation guard. The backend confirmation checks remain authoritative even if an agent or external MCP client behaves incorrectly.

## Tests and evaluation

Run the automated tests from the repository root:

```bash
pytest -q
```

The repository includes API authentication tests and MCP client/checkout smoke-test scripts. The MCP scripts prompt for a token and currently target the local MCP endpoint; update their URL when testing a remote deployment.

**Evaluation status:** the required reproducible end-to-end runner for at least 25 supplied intents, with task success, constraint violations, average tool calls, latency, and cost, is not yet complete. No aggregate evaluation metrics are claimed here. Add the runner and its raw results under `evals/` before reporting M6 as complete. Do not interpret a passing unit test suite or a manual MCP walkthrough as a 25-intent evaluation.

## Feature status

| Requirement | Current implementation status |
|---|---|
| User registration, login, profile, JWT | Implemented |
| Evaluation-token endpoint | Implemented |
| Restaurant and menu API | Implemented |
| Per-user cart operations | Implemented |
| Order preview and confirmation ID | Implemented |
| MCP Streamable HTTP endpoint and eight tools | Implemented |
| MCP bearer-token authentication | Implemented |
| Gemini agent calling the MCP tools | Implemented |
| Diet/allergen checks in cart and checkout services | Implemented |
| Budget and closed-restaurant checks at checkout | Implemented |
| Explicit order confirmation in Genie | Implemented in agent flow; backend confirmation ID is authoritative |
| Automated 25+ intent evaluation and metrics | Pending |
| Full automated order-status progression simulator | Not yet demonstrated by the current documented test scripts |
| Production deployment verification | In progress; verify health, database connectivity, CORS, and remote MCP access before treating as live |

## Deployment notes

The intended split deployment is:

- **Frontend:** Vercel, with the project root set to `frontend`, Vite as the framework preset, and `VITE_API_URL` set to the backend's public origin.
- **Backend:** Render, running the FastAPI application with the repository root as its working directory.
- **Database:** Render PostgreSQL in the same region as the backend where possible.

Typical Render commands from the repository root:

```bash
pip install -r requirements.txt
uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
```

Before a production demo:

- Set `DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`, and `MCP_SERVER_URL` in the backend service environment.
- Use the database provider's **internal** connection URL for a backend service in the same private network/region.
- Set `MCP_SERVER_URL` to the deployed backend origin plus `/mcp`.
- Set `VITE_API_URL` in Vercel and redeploy the frontend after changing it.
- Add the exact deployed frontend origin to the FastAPI CORS allowlist. The current code only lists the two localhost development origins, so a remote browser frontend will otherwise be blocked.
- Confirm `GET /health`, `GET /docs`, a real authenticated API request, and an MCP `initialize` plus `tools/list` request against the deployed service.
- Ensure the PostgreSQL instance remains available for the required evaluation window; check the provider's free-tier expiry and retention limits.
- Load the restaurant and dish dataset into the deployed database before the demo.

A Vercel deployment showing a successful build does not mean the API, database, Gemini agent, or MCP endpoint is healthy. Test each component separately.

## Known limitations

- Orders are stored in Twiggy Genie's own database. No real restaurant or delivery-provider integration is present.
- The current order service supports placement, tracking, and cancellation of eligible placed orders. A complete timed progression through every lifecycle state should be treated as pending until verified in code and in a deployed test.
- The required 25-intent evaluation harness and measured metrics are not yet available in this repository.
- The current CORS configuration is localhost-only and must be updated for the deployed frontend origin.
- Database table creation on startup is not a substitute for a repeatable dataset import or production migration workflow.
- Deployment health must be rechecked after environment-variable or configuration changes.

## License

No license has been specified yet. All rights to the challenge-provided dataset remain subject to the dataset and challenge terms.
