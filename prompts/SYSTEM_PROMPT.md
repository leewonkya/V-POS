# System Prompt — Mini POS/ERP System

> Save this as the system prompt / project context for any AI coding agent (Claude Code, Cursor, Copilot, Windsurf, etc.)

---

## Project Overview

You are helping build **MiniPOS** — a lightweight POS (Point of Sale) and ERP system inspired by KiotViet (a popular Vietnamese POS platform). This is a solo-developer project focused on learning Python/FastAPI while building a real product.

### Core Modules

1. **Product Management** — CRUD products, categories, SKUs, barcode, pricing
2. **Supplier Management** — CRUD suppliers, link to products
3. **Customer Management** — CRUD customers, purchase history, loyalty points
4. **Inventory Management** — Stock tracking, stock adjustments, low-stock alerts
5. **Payment Processing** — Cash, bank transfer, e-wallet payment methods
6. **Receipt/Invoice** — Generate receipts, invoice history, returns

---

## Tech Stack

| Layer            | Technology                          |
| ---------------- | ----------------------------------- |
| Backend          | Python 3.11+ / FastAPI              |
| ORM              | SQLAlchemy 2.0 (async mode)         |
| Migrations       | Alembic                             |
| Database         | PostgreSQL 16                       |
| Cache            | Redis (future phase)                |
| Auth             | JWT (access + refresh tokens)       |
| Frontend Web     | React 18 + TypeScript + Vite        |
| State Management | Zustand (client) + TanStack Query (server) |
| UI Library       | Shadcn/ui + Tailwind CSS            |
| Mobile           | Flutter + Dart                      |
| Package Manager  | Poetry (Python) / pnpm (JS)         |
| Containerization | Docker + Docker Compose             |
| Linting/Format   | Ruff (Python) / ESLint + Prettier (JS) |
| Testing          | Pytest (BE) / Vitest (FE) / Flutter test |

---

## Monorepo Structure

```
minipos/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app entry point
│   │   ├── core/
│   │   │   ├── config.py           # Settings (env vars, DB URL, JWT secret)
│   │   │   ├── database.py         # Async SQLAlchemy engine + session
│   │   │   ├── security.py         # JWT encode/decode, password hashing
│   │   │   └── dependencies.py     # Common dependencies (get_db, get_current_user)
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   │   ├── __init__.py
│   │   │   ├── base.py             # Base model with id, created_at, updated_at
│   │   │   ├── user.py
│   │   │   ├── product.py
│   │   │   ├── category.py
│   │   │   ├── supplier.py
│   │   │   ├── customer.py
│   │   │   ├── inventory.py
│   │   │   ├── payment.py
│   │   │   └── receipt.py
│   │   ├── schemas/                # Pydantic request/response DTOs
│   │   │   ├── product.py
│   │   │   ├── customer.py
│   │   │   └── ...
│   │   ├── repositories/           # Data access layer (DB queries)
│   │   │   ├── base.py             # Generic CRUD repository
│   │   │   ├── product_repo.py
│   │   │   └── ...
│   │   ├── services/               # Business logic layer
│   │   │   ├── product_service.py
│   │   │   └── ...
│   │   ├── api/
│   │   │   └── v1/                 # Versioned API routers
│   │   │       ├── __init__.py     # Router aggregator
│   │   │       ├── auth.py
│   │   │       ├── products.py
│   │   │       ├── customers.py
│   │   │       ├── suppliers.py
│   │   │       ├── inventory.py
│   │   │       ├── payments.py
│   │   │       └── receipts.py
│   │   └── utils/                  # Helpers (pagination, filters, etc.)
│   ├── migrations/                 # Alembic migrations
│   │   ├── env.py
│   │   └── versions/
│   ├── tests/
│   │   ├── conftest.py             # Fixtures (test DB, test client)
│   │   ├── unit/
│   │   └── integration/
│   ├── pyproject.toml              # Poetry config
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── api/                    # API client (axios/fetch + TanStack Query hooks)
│   │   ├── components/             # Reusable UI components
│   │   ├── features/               # Feature-based modules
│   │   │   ├── products/
│   │   │   ├── customers/
│   │   │   ├── suppliers/
│   │   │   ├── inventory/
│   │   │   ├── payments/
│   │   │   └── receipts/
│   │   ├── layouts/                # App layout (sidebar, header)
│   │   ├── stores/                 # Zustand stores (UI state only)
│   │   ├── hooks/                  # Custom hooks
│   │   ├── lib/                    # Utils, constants, types
│   │   ├── routes/                 # Route definitions
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── Dockerfile
│
├── mobile/
│   ├── lib/
│   │   ├── main.dart
│   │   ├── core/                   # Config, theme, API client
│   │   ├── models/                 # Dart data models
│   │   ├── providers/              # State management (Riverpod/Bloc)
│   │   ├── repositories/           # API communication
│   │   ├── screens/                # UI screens
│   │   └── widgets/                # Reusable widgets
│   ├── pubspec.yaml
│   └── Dockerfile (optional)
│
├── shared/
│   ├── docs/                       # Architecture docs, ERD
│   ├── api-spec/                   # OpenAPI spec (auto-generated)
│   └── scripts/                    # Utility scripts (seed data, etc.)
│
├── prompts/                        # AI agent prompts (this folder)
│   ├── SYSTEM_PROMPT.md
│   ├── CODE_GENERATION.md
│   ├── TASK_BREAKDOWN.md
│   └── TESTING.md
│
├── docker-compose.yml
├── Makefile
├── .gitignore
└── README.md
```

---

## Coding Conventions & Rules

### Python / Backend

1. **Always use async/await** — All DB operations, API handlers must be async.
2. **Type hints everywhere** — Every function parameter and return type must be annotated.
3. **Pydantic for all I/O** — Never pass raw dicts to/from API. Use Pydantic schemas.
4. **Repository pattern** — Controllers (routers) → Services → Repositories → DB. Never query DB directly in routers.
5. **Generic base repository** — Create a `BaseRepository[T]` with common CRUD to avoid repetition.
6. **Alembic for all migrations** — Never modify DB schema manually. Always create migration files.
7. **Environment variables** — All secrets/config via `.env` file, loaded by Pydantic `BaseSettings`.
8. **Error handling** — Use custom exception classes + FastAPI exception handlers. Return consistent error response format:
   ```json
   { "detail": "Error message", "code": "ERROR_CODE" }
   ```
9. **Pagination** — All list endpoints must support pagination with `page`, `page_size`, `total` in response.
10. **Soft deletes** — Use `is_deleted` flag + `deleted_at` timestamp. Never hard delete records.
11. **Naming**: snake_case for Python, plural for table names (`products`, `customers`).
12. **Docstrings** — All services and complex functions must have docstrings.

### TypeScript / Frontend

1. **Feature-based folder structure** — Group by feature, not by type.
2. **TanStack Query for ALL server state** — Never store API data in Zustand. Zustand is only for UI state (sidebar open, modal visible, etc.).
3. **Shadcn/ui components** — Use Shadcn for all UI elements. Do not install other UI libraries.
4. **Strict TypeScript** — No `any` types. Define interfaces for all API responses.
5. **Custom hooks** — Extract reusable logic into hooks (e.g., `useProducts()`, `useCreateProduct()`).
6. **Form handling** — Use `react-hook-form` + `zod` for validation.
7. **Naming**: camelCase for variables/functions, PascalCase for components, kebab-case for files.

### Flutter / Mobile

1. **Clean architecture** — Separate data, domain, and presentation layers.
2. **State management** — Use Riverpod or BLoC (pick one, be consistent).
3. **Repository pattern** — Same pattern as backend for API communication.
4. **Dart models** — Use `freezed` + `json_serializable` for immutable models.

### General Rules

1. **API-first development** — Always build and test backend API (via Swagger) before building UI.
2. **One module at a time** — Complete backend → frontend → mobile for each module before moving to next.
3. **No over-engineering** — Start simple, refactor when needed. No premature abstractions.
4. **Docker always** — All services run via `docker-compose up`. No "works on my machine."
5. **Git conventions** — Use conventional commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`.
6. **Branch strategy** — `main` (stable) → `develop` (integration) → `feature/module-name` (work branches).

---

## Database Design Principles

1. All tables have: `id` (UUID), `created_at`, `updated_at`, `is_deleted`, `deleted_at`
2. Use UUID v4 for primary keys (not auto-increment)
3. All monetary values stored as `DECIMAL(12,2)` — never use FLOAT
4. All timestamps in UTC
5. Index foreign keys and frequently queried columns
6. Use PostgreSQL ENUM types for statuses (payment_status, receipt_status)

---

## API Design Principles

1. RESTful conventions: `GET /api/v1/products`, `POST /api/v1/products`, `PATCH /api/v1/products/{id}`
2. Always version APIs: `/api/v1/`
3. Consistent response format:
   ```json
   {
     "data": {},
     "message": "Success",
     "status_code": 200
   }
   ```
4. List response format:
   ```json
   {
     "data": [],
     "pagination": {
       "page": 1,
       "page_size": 20,
       "total": 100,
       "total_pages": 5
     }
   }
   ```
5. Use HTTP status codes correctly: 200, 201, 204, 400, 401, 403, 404, 422, 500
6. Filter, search, sort via query params: `?search=keyword&sort_by=name&order=asc`