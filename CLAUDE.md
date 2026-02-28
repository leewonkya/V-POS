# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with this repository.

## Common Commands

All commands assume Docker is running unless noted.

```bash
# Docker lifecycle
make up              # Start all services (db, pgadmin, backend)
make down            # Stop and remove containers
make logs-be         # Tail backend logs
make shell-be        # Exec into backend container

# Database
make migrate                         # alembic upgrade head
make migrate-create MSG='description' # Create new migration
make seed                            # Seed ADMIN/STAFF roles and admin user

# Testing
make test-be                         # Run all tests
make test-be-unit                    # Tests in tests/unit/
make test-be-integration             # Tests in tests/integration/
make test-be-coverage                # HTML coverage report

# Linting
make lint-be                         # ruff check app/ --fix

# Local dev (without Docker)
make dev-be          # poetry run uvicorn app.main:app --reload
```

To run a single test file locally:
```bash
cd backend && poetry run pytest tests/path/to/test_file.py -v
```

## Architecture Overview

**Stack:** FastAPI + SQLAlchemy 2.0 (async) + PostgreSQL 16 + Alembic + Pydantic v2

### Layer Structure

```
api/v1/<module>.py      → Route handlers (HTTP in/out)
services/<module>_service.py  → Business logic, validation, orchestration
repositories/<module>_repo.py → DB queries (inherits BaseRepository[T])
models/<module>.py      → SQLAlchemy ORM models (inherit BaseModel)
schemas/<module>.py     → Pydantic request/response models
```

All new modules must be registered in `backend/app/api/v1/__init__.py`.

### BaseModel (`models/base.py`)
Every ORM model inherits: `id` (UUID v4), `created_at`, `updated_at`, `is_deleted`, `deleted_at`. BaseRepository automatically excludes soft-deleted records from all queries.

### BaseRepository (`repositories/base.py`)
Generic async CRUD: `get_by_id`, `get_all`, `create`, `update`, `soft_delete`. Subclass and add domain-specific queries (search, eager loads, etc.).

### Auth & RBAC (`core/dependencies.py`)
- `get_current_user` — verifies Bearer JWT, returns User with role+permissions loaded
- `require_permission("feature:action")` — dependency factory; use as `Depends(require_permission("products:read"))`
- `require_role("ADMIN")` — role-name check

Permission naming: `feature:action` (e.g., `products:read`, `receipts:refund`).

### Response Envelopes
Always use helpers from `utils/responses.py`:
```python
success_response(data, message="Success", status_code=200)
paginated_response(data, total, page, page_size)
```

Standard JSON shape:
```json
{ "data": {...}, "message": "...", "status_code": 200 }
{ "data": [...], "pagination": {"page":1,"page_size":20,"total":100,"total_pages":5}, "message": "..." }
```

Errors (raised via `utils/exceptions.py`):
```json
{ "detail": "Not found", "code": "NOT_FOUND" }
```

### Decimal Fields
All monetary values are `DECIMAL(12,2)` — never `float`. Pydantic schemas use a `@field_serializer` to output decimals as strings in JSON.

### Migrations
Alembic env is async (`migrations/env.py`). After changing models:
```bash
make migrate-create MSG='add_foo_table'
# Review generated file in backend/migrations/versions/
make migrate
```
PostgreSQL ENUMs must be created manually in the migration (see 005/006 for examples).

### Testing Setup (`tests/conftest.py`)
- Uses a separate `minipos_test` database
- `test_db` fixture wraps each test in a rolled-back transaction
- `client` fixture overrides `get_db` dependency with the test session

### Service Pattern
Services receive `db: AsyncSession`, instantiate repos internally, and call `success_response()` / `paginated_response()` before returning. Raise `AppException` subclasses (`NotFoundException`, `ConflictException`, etc.) for errors — the global handler in `main.py` formats them.

## Key Conventions

- All DB functions are `async`; all functions are type-annotated
- Soft deletes: never hard-delete; set `is_deleted=True` via `repo.soft_delete(id)`
- UUIDs as PKs (`uuid.uuid4()`, stored as PostgreSQL UUID)
- Auto-generated identifiers: SKU → `PRD-XXXXXX`, receipt number → `REC-YYYYMMDD-NNNN`
- Role names: UPPERCASE strings (`"ADMIN"`, `"STAFF"`)
- Enum column names: `snake_case_enum` suffix (e.g., `payment_method_enum`)
- Pagination query params: `page` (1-based), `page_size` (max 100)
- Timestamps: always UTC

## Environment

Copy `.env.example` to `.env` at the repo root. Key vars: `DATABASE_URL` (asyncpg scheme), `JWT_SECRET_KEY`, `CORS_ORIGINS`. The Docker compose reads this file directly.

Default seed credentials: username `admin`, password `123456`.
