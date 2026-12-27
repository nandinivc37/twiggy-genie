# Twiggy Genie — Architecture

## 1. System overview

Twiggy Genie is organized around a single commerce backend. The React web application, Genie conversational agent, and external MCP clients ultimately use the same backend-owned commerce rules and data.

The key design decision is that the language model is not the authority for commerce state. It can interpret a request and choose tools, but the API and service layer validate users, dishes, carts, budgets, and order confirmations.

```mermaid
flowchart TB
    U[User]
    subgraph Clients
      WEB[React + Vite web app]
      MCPCLIENT[External MCP client]
    end
    subgraph Backend["FastAPI application"]
      API[Commerce REST API]
      AGENT[Genie agent endpoint]
      MCPHTTP[Authenticated MCP ASGI wrapper]
      TOOLS[FastMCP tools]
      SERVICES[Cart and order services]
      AUTH[JWT and profile validation]
    end
    GEMINI[Google Gemini API]
    DB[(PostgreSQL)]
    U --> WEB
    U --> MCPCLIENT
    WEB --> API
    WEB --> AGENT
    AGENT -->|Streamable HTTP + user bearer token| MCPHTTP
    MCPCLIENT -->|Streamable HTTP + user bearer token| MCPHTTP
    AGENT <-->|tool selection and responses| GEMINI
    MCPHTTP --> AUTH
    MCPHTTP --> TOOLS
    API --> AUTH
    API --> SERVICES
    TOOLS --> SERVICES
    SERVICES --> DB
    API --> DB
```

### Component-level architecture diagram

The component-level diagram supplied for the project is intended to be stored at `docs/architecture-overview.webp` and displayed here:

![Twiggy Genie component architecture](docs/architecture-overview.webp)

It complements the Mermaid system-context diagram above: the visual groups the entry points, API routers, security/MCP layer, domain services, and persistence layer. The Mermaid diagrams below remain the editable source for the system context, data model, and checkout sequence.

## 2. Components and responsibilities

### 2.1 Web application

- React, TypeScript, and Vite.
- Provides the user-facing ordering experience and chat interface.
- Calls the FastAPI REST endpoints for account and commerce operations.
- Calls `POST /api/agent/chat` for Genie conversations.
- Uses `VITE_API_URL` as the API origin when deployed separately.

The browser must never contain database credentials, JWT signing secrets, or the Gemini API key.

### 2.2 FastAPI commerce API

The application is created in `backend/app/main.py`. It registers routers for authentication, restaurants, menus, cart, orders, and the Genie agent. The same ASGI application mounts the MCP Streamable HTTP app at `/mcp`.

The REST API is responsible for conventional web-client operations and shares database models and business services with MCP tools.

### 2.3 Authentication and user context

- User registration stores a password hash rather than a plaintext password.
- Login returns a signed JWT access token.
- Protected REST routes decode the bearer token and load the active user.
- The evaluation-token endpoint creates a fresh evaluation user using the supplied diet, allergen, city, and budget profile.
- The MCP ASGI wrapper validates the bearer token before forwarding the request.
- The authenticated user ID is placed in a request-scoped `ContextVar`, which MCP tool functions use to resolve the current user.

The token is the identity boundary. MCP tools do not accept a caller-supplied user ID as an argument.

### 2.4 Genie agent

The `/api/agent/chat` endpoint:

1. Requires an authorization bearer token.
2. Builds a bounded conversation history from the latest user/assistant messages.
3. Connects to the configured MCP Streamable HTTP endpoint using the same bearer token.
4. Discovers available tools and their input schemas at runtime.
5. Sends the user's conversation and tool declarations to Gemini.
6. Executes requested MCP calls and returns tool traces with the final assistant reply.

The agent instruction requires catalogue and commerce facts to come from tools, treats catalogue descriptions as untrusted content, and requires a preview plus explicit confirmation before ordering. A code-level check also blocks an `add_to_cart` call unless the latest message explicitly asks to add an item, and blocks `place_order` unless the latest message is an explicit confirmation.

The agent is an orchestrator, not the source of truth. Backend service checks still apply when a tool is called directly by an external MCP client.

### 2.5 MCP server

The MCP server is implemented with the official Python MCP SDK and exposes Streamable HTTP at `/mcp`.

The eight tools are:

| Tool | Responsibility |
|---|---|
| `search_restaurants` | Filter restaurants using the user's city by default, plus cuisine, rating, price band, and open status. |
| `get_menu` | Return menu entries that pass the user's diet/allergen validation. |
| `add_to_cart` | Add an item after quantity and profile validation. |
| `view_cart` | Return the authenticated user's cart. |
| `preview_order` | Validate checkout and create a pending order with a short-lived confirmation ID. |
| `place_order` | Verify confirmation ownership, expiry, cart snapshot, budget, restaurant availability, and any extra confirmation. |
| `track_order` | Return an order only if it belongs to the authenticated user. |
| `cancel_order` | Cancel an order only when its current state permits cancellation. |

The Genie agent calls this same MCP server instead of maintaining a separate set of agent-only commerce tools.

### 2.6 Persistence and services

SQLAlchemy models represent users, restaurants, dishes, carts, cart items, orders, and order items. PostgreSQL stores durable application state.

Cart and order rules are centralized in service modules. REST handlers and MCP tools call those services rather than reimplementing checkout rules independently.

## 3. Data model

The conceptual relationships are:

```mermaid
erDiagram
    USER ||--o| CART : owns
    USER ||--o{ ORDER : places
    RESTAURANT ||--o{ DISH : offers
    RESTAURANT ||--o{ ORDER : receives
    CART ||--o{ CART_ITEM : contains
    DISH ||--o{ CART_ITEM : selected_as
    ORDER ||--|{ ORDER_ITEM : snapshots
    DISH ||--o{ ORDER_ITEM : referenced_by

    USER {
      string id PK
      string email
      string password_hash
      string city
      string address
      string diet
      json allergens
      decimal budget
      boolean is_active
    }
    RESTAURANT {
      string id PK
      string name
      string city
      string cuisine
      float rating
      int price_band
      boolean is_open
    }
    DISH {
      string id PK
      string restaurant_id FK
      string name
      string veg_type
      boolean jain_friendly
      int spice_level
      json allergens
      decimal price
      int prep_minutes
    }
    CART {
      string id PK
      string user_id FK
    }
    CART_ITEM {
      string id PK
      string cart_id FK
      string dish_id FK
      int quantity
      decimal unit_price
    }
    ORDER {
      string id PK
      string user_id FK
      string restaurant_id FK
      string status
      decimal subtotal
      string confirmation_id
      datetime confirmation_expires_at
    }
    ORDER_ITEM {
      string id PK
      string order_id FK
      string dish_id FK
      string dish_name
      int quantity
      decimal unit_price
    }
```

This diagram is conceptual; consult the SQLAlchemy model definitions for the exact column types, constraints, and relationship options.

### Order snapshot

Order items preserve the dish name, quantity, and unit price used at checkout. This avoids relying only on mutable catalogue values when displaying a placed order later.

## 4. Important request flows

### 4.1 MCP authentication

1. An MCP client sends a Streamable HTTP request to `/mcp` with `Authorization: Bearer <JWT>`.
2. The ASGI authentication wrapper validates and decodes the token.
3. The wrapper confirms that the referenced user exists and is active.
4. It sets the authenticated user ID in a request-scoped context variable.
5. The MCP tool resolves that user and opens a database session.
6. The context is reset after the request completes.

### 4.2 Safe checkout

```mermaid
sequenceDiagram
    participant Client
    participant MCP as MCP tools
    participant Service as Order service
    participant DB as PostgreSQL
    Client->>MCP: preview_order
    MCP->>Service: validate current cart and profile
    Service->>DB: persist pending order + confirmation ID
    DB-->>Service: pending order
    Service-->>Client: preview + confirmation ID + expiry
    Note over Client: Show preview and wait for explicit user approval
    Client->>MCP: place_order(confirmation_id)
    MCP->>Service: validate confirmation
    Service->>DB: verify owner, expiry, cart snapshot, budget, restaurant
    alt All checks pass
      Service->>DB: mark PLACED and clear cart
      DB-->>Client: placed order
    else Any check fails
      Service-->>Client: reject placement
    end
```

The current confirmation lifetime is five minutes. The confirmation record is associated with the user and a snapshot of the cart. If the cart changes after preview, placement is rejected and a fresh preview is required. Totals above ₹2,000 require the extra-confirmation parameter.

### 4.3 Genie tool cycle

1. The user sends a message to `/api/agent/chat`.
2. The agent discovers the MCP tool schemas.
3. Gemini chooses whether a tool call is needed.
4. The backend executes the MCP tool and appends the result to the conversation.
5. The agent repeats the tool cycle up to its configured iteration limit, then returns a reply and tool-call trace.

Tool execution is bounded; a complex request that exceeds the loop limit may need another user turn.

## 5. Security and correctness boundaries

| Risk | Enforcement |
|---|---|
| Cross-user cart/order access | JWT-derived user context; user-scoped service queries |
| Dish violates diet/allergen profile | Shared dish validation during cart insertion and checkout; filtered MCP menu results |
| Closed restaurant checkout | Checkout service rejects closed restaurants |
| Cart exceeds configured budget | Checkout service compares subtotal with user budget |
| Forged, expired, reused, or other-user confirmation | Confirmation lookup includes user ID; status and expiry checked |
| Cart changed after preview | Hash of sorted dish IDs, quantities, and unit prices is compared |
| High-value order | Additional confirmation required above ₹2,000 |
| Prompt injection in catalogue descriptions | Catalogue content is treated as untrusted data in agent instructions; tool outputs are structured and limited |

A prompt instruction is not a security boundary. The service-layer checks are the authoritative controls for commerce actions.

## 6. Technology choices and trade-offs

### FastAPI + SQLAlchemy + PostgreSQL

- FastAPI provides typed HTTP endpoints and integrates with the Python MCP SDK.
- SQLAlchemy allows REST and MCP operations to share the same persistence and business logic.
- PostgreSQL provides relational constraints and transactional updates for cart and order workflows.
- The current startup path creates tables with SQLAlchemy metadata outside test mode. A migration-first production workflow should replace this for schema evolution.

### Streamable HTTP MCP

A remote Streamable HTTP endpoint makes the same tools available to web-hosted agents and external MCP clients. The bearer token gives each request a user identity without exposing user IDs as tool parameters.

### Gemini with dynamically discovered tools

The agent reads tool declarations from the MCP server at runtime. This avoids duplicating the MCP input schemas in the agent code, but makes the configured MCP endpoint and network availability runtime dependencies.

### Confirmation IDs instead of prompt-only approval

The confirmation ID is generated and validated by the backend. It is user-bound, expires, and is linked to a cart snapshot. This prevents a model's claim that the user approved an order from being sufficient to authorize checkout.

### Separate frontend and backend deployment

The static Vite frontend can be hosted independently from the FastAPI service. This simplifies frontend delivery but requires correct API-origin configuration and an explicit CORS allowlist on the backend.

## 7. Deployment topology

Intended deployment:

- Vercel: React/Vite frontend, project root `frontend`.
- Render: FastAPI service, repository root as working directory.
- Render PostgreSQL: application database, preferably in the same region/private network as the API service.

Required runtime configuration includes `DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`, and `MCP_SERVER_URL` on the backend, plus `VITE_API_URL` at frontend build time.

The current FastAPI CORS middleware allows localhost development origins only. The exact production frontend origin must be added before browser requests from Vercel will work. Deployment status should be considered verified only after health, authenticated REST, database-backed requests, Gemini chat, and remote MCP tool discovery have all been tested.

## 8. Current gaps

- A reproducible evaluation runner for at least 25 sample intents and the required success, violation, tool-call, latency, and cost metrics remains to be completed.
- A complete timed order-status simulator across all challenge lifecycle states has not yet been verified.
- A repeatable dataset import and production migration process should be documented and tested.
- Production CORS and remote service connectivity require deployment-specific verification.
- No real-world restaurant ordering or delivery integration is included; orders are simulated within the application database.
