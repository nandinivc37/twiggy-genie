# Twiggy Genie 🍔

**Order food from any AI assistant, over MCP.**

Twiggy Genie is an AI-powered food ordering platform that lets users discover restaurants, explore menus, manage carts, preview orders, and place orders through natural-language conversations.

It combines a commerce backend, an authenticated Model Context Protocol (MCP) server, and Genie — a Gemini-powered conversational ordering agent.

## Live Demo

| Component | URL |
|---|---|
| Frontend | https://twiggy-genie-seven-khaki.vercel.app/ |
| Backend API | https://twiggy-genie-api-pmzj.onrender.com |
| API Documentation | https://twiggy-genie-api-pmzj.onrender.com/docs |
| MCP Endpoint | https://twiggy-genie-api-pmzj.onrender.com/mcp |

> Deployment URLs are listed for reference. Production functionality, including MCP connectivity and frontend-to-backend integration, should be verified before treating every component as operational.

## Problem

Food ordering traditionally requires users to navigate multiple screens, apply filters, inspect menus, and manually manage their carts.

Twiggy Genie makes this conversational. A user can express a request such as:

> "Find me something spicy under ₹300. I'm vegetarian and allergic to peanuts."

Genie interprets the request, uses the same commerce tools exposed through MCP, and helps the user complete an order while enforcing important ordering constraints.

## Features

### Authentication and User Profiles
- User registration and login.
- JWT-based authentication.
- Individual user profiles.
- Dietary preferences: vegetarian, non-vegetarian, Jain and eggetarian.
- Allergen preferences and default budget.
- Delivery address management.
- User-specific carts and orders.

### Restaurant Discovery and Commerce
- Restaurant discovery across six Indian cities.
- Menu browsing and dish details.
- Dietary, allergen, price and availability checks.
- Cart creation and management.
- Order preview before checkout.
- Order tracking and cancellation.
- Simulated order lifecycle.

### MCP Server
Twiggy Genie exposes its commerce functionality through an authenticated Streamable HTTP MCP server.

The MCP endpoint is:

`/mcp`

Available tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Discover restaurants using user requirements. |
| `get_menu` | Retrieve a restaurant's menu. |
| `add_to_cart` | Add eligible dishes to the user's cart. |
| `view_cart` | Inspect the current cart. |
| `preview_order` | Validate and preview an order before checkout. |
| `place_order` | Place an order using a valid confirmation ID. |
| `track_order` | Retrieve order status. |
| `cancel_order` | Cancel an eligible order. |

Every MCP request requires a user-specific Bearer token.

### Genie AI Agent
- Natural-language food discovery and ordering.
- Gemini-powered tool calling.
- Uses MCP tools for commerce operations.
- Supports conversational cart modifications.
- Requires explicit confirmation before placing an order.
- Does not treat restaurant descriptions as trusted instructions.

### Safety and Ordering Guardrails
Important constraints are enforced in application logic, not only through AI prompts:

- Dietary restrictions are checked before adding dishes.
- Allergen restrictions are checked before adding dishes.
- Order previews validate cart contents and user constraints.
- Order placement requires a valid, unexpired confirmation ID.
- The cart is checked against the previewed cart snapshot.
- Orders above ₹2,000 require additional confirmation.
- Closed restaurants cannot accept orders.
- Restaurant descriptions are treated as untrusted data.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, TypeScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT, PyJWT |
| AI model | Google Gemini |
| AI integration | Google Gen AI SDK |
| Agent-to-tool communication | MCP Python SDK |
| MCP transport | Streamable HTTP |
| Frontend hosting | Vercel |
| Backend hosting | Render |

## Architecture Overview

```mermaid
flowchart TD
    U[User] --> FE[React + Vite Frontend]
    FE --> API[FastAPI Commerce API]
    FE --> AG[Genie Agent]
    AG --> GEM[Gemini API]
    AG --> MCP[MCP Client]
    MCP --> MS[MCP Server]
    MS --> SVC[Commerce Services]
    API --> SVC
    SVC --> DB[(PostgreSQL)]
    SVC --> SIM[Order Status Simulator]
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the detailed architecture, data model, security design and trade-offs.

## Dataset

The application is designed around the provided Twiggy dataset:

- 120 restaurants.
- 3,000 dishes.
- Six cities: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.
- 40 sample user intents.

The dataset includes restaurant and dish information such as cuisine, dietary classification, allergens, price, spice level, preparation time, rating and location.

Some restaurant descriptions contain prompt-injection attempts. These are treated as untrusted content.

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js and npm
- PostgreSQL
- Google Gemini API key
- Git

### 1. Clone the repository

```bash
git clone https://github.com/nandinivc37/twiggy-genie.git
cd twiggy-genie
```

### 2. Backend setup

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

If you use the backend-specific dependency file instead, install:

```bash
pip install -r backend/requirements.txt
```

Create a `.env` file in the repository root:

```env
APP_ENV=development
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
JWT_SECRET_KEY=replace_with_a_long_random_secret
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
MCP_SERVER_URL=http://127.0.0.1:8000/mcp
```

Use your own PostgreSQL credentials and API key. Never commit `.env` or production secrets.

Start the backend:

```bash
uvicorn backend.app.main:app --reload
```

The API should be available at:

`http://localhost:8000`

Interactive API documentation:

`http://localhost:8000/docs`

### 3. Frontend setup

Open another terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

The frontend should be available at:

`http://localhost:5173`

### 4. MCP connection

The MCP server is mounted at:

```text
http://localhost:8000/mcp
```

Use a valid user JWT as the Bearer token when connecting an MCP client.

For remote deployment, replace the local URL with the deployed backend URL.

## Getting a Test Token

The evaluation token endpoint creates a fresh user with the requested profile.

**Endpoint**

```http
POST /api/eval/token
Content-Type: application/json
```

**Example request**

```json
{
  "diet": "veg",
  "allergens": ["peanuts"],
  "city": "Bengaluru",
  "budget": 500
}
```

Supported diet values:

- `veg`
- `jain`
- `eggetarian`
- `nonveg`

**Example response**

```json
{
  "token": "YOUR_JWT_TOKEN"
}
```

Use the returned token in the MCP client's authorization header:

```http
Authorization: Bearer YOUR_JWT_TOKEN
```

The token is user-specific. Do not share real tokens or commit them to the repository.

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| GET | `/api/auth/me` | Retrieve current profile |
| PATCH | `/api/auth/me/address` | Update delivery address |
| POST | `/api/eval/token` | Generate an evaluation token |
| GET | `/api/restaurants/` | Discover restaurants |
| GET | `/api/restaurants/{id}/menu` | Retrieve a menu |
| GET | `/api/cart/` | View cart |
| POST | `/api/cart/items` | Add cart item |
| PATCH | `/api/cart/items/{id}` | Update cart item |
| DELETE | `/api/cart/items/{id}` | Remove cart item |
| DELETE | `/api/cart/` | Clear cart |
| POST | `/api/orders/preview` | Preview an order |
| POST | `/api/orders/place` | Place an order |
| GET | `/api/orders/{order_id}` | Track an order |
| POST | `/api/orders/{order_id}/cancel` | Cancel an order |
| POST | `/api/agent/chat` | Chat with Genie |

See `/docs` for the exact request and response schemas.

## Testing

The repository includes automated tests for authentication and MCP-related functionality.

Run the test suite:

```bash
python -m pytest -q
```

The test suite has previously reported **183 passed and 1 skipped** during development. This is a historical test result, not a claim that the latest repository state has been re-tested.

Additional checks should include:
- Authentication and user isolation.
- Restaurant and menu retrieval.
- Cart operations.
- MCP tool discovery and invocation.
- Confirmation-required order placement.
- Dietary and allergen restrictions.
- Budget and restaurant availability constraints.
- Prompt-injection resistance.

## Evaluation

The challenge requires an end-to-end evaluation of at least 25 sample intents.

The evaluation should report:

| Metric | Description |
|---|---|
| Task success rate | Percentage of intents completed as expected |
| Constraint violations | Dietary, allergen, budget or confirmation violations |
| Average tool calls | Mean number of MCP tool calls per task |
| Average latency | Mean end-to-end execution time |
| Estimated cost | Model/API cost per task and overall |

**Evaluation status:** Final reproducible evaluation results are pending. No numerical results are claimed here until the evaluation script has been run against the required sample intents.

## AI Usage

Genie uses Google Gemini for natural-language interpretation and tool selection.

The AI agent:
1. Interprets the user's food request.
2. Identifies relevant commerce operations.
3. Uses MCP tools to retrieve restaurant, menu and cart information.
4. Uses tool results rather than inventing product or order information.
5. Requests clarification when necessary.
6. Presents an order preview and waits for explicit confirmation.
7. Uses the order placement tool only after confirmation.

Business rules such as allergen checks, dietary checks and order confirmation are enforced by backend services independently of the model's instructions.

## Deployment

The application uses separate hosting for its frontend and backend:

- **Vercel:** React/Vite frontend.
- **Render:** FastAPI backend and PostgreSQL database.

Production environment variables must be configured in the respective hosting dashboards. In particular:

- `VITE_API_URL` must point to the deployed backend.
- `DATABASE_URL` must point to the deployed PostgreSQL database.
- `JWT_SECRET_KEY` and `GEMINI_API_KEY` must be configured securely.
- `MCP_SERVER_URL` must point to the deployed MCP endpoint when the remote agent is used.
- Backend CORS must allow the deployed frontend origin.

The current free-tier database has a provider-defined expiry. Long-term availability through January 31, 2027 must be verified and maintained.

## Limitations and Future Improvements

- Reproducible evaluation of at least 25 sample intents.
- Production verification with an independent MCP client.
- Continuous order-status updates in chat.
- Preference memory from previous orders.
- Improved streaming tool-call visibility.
- Voice and Hinglish ordering.
- Production database availability and monitoring.

## License

This project was developed as part of the India AI Open challenge. Add the appropriate license and dataset attribution before redistributing the repository or its contents.

---

**Twiggy Genie — food ordering, made conversational.**