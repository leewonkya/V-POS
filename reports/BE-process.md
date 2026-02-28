# MiniPOS — Backend Development Progress

> Last updated: 2026-02-28
> Purpose: Track backend build state across sessions.

---

## Project Overview

**MiniPOS** — lightweight POS/ERP system (KiotViet-inspired), solo learning project.

| Layer    | Technology |
|----------|------------|
| Backend  | Python 3.11 / FastAPI / SQLAlchemy 2.0 async |
| Database | PostgreSQL 16 |
| Migrations | Alembic (async) |
| Auth     | JWT (python-jose) + passlib bcrypt |
| DevOps   | Docker Compose + pgAdmin 4 |
| Testing  | pytest-asyncio + httpx |
| Packages | Poetry |

---

## Completed Modules ✅

### Module 0 — Docker + Scaffolding
| File | Description |
|------|-------------|
| `docker-compose.yml` | Services: `db` (postgres:16), `pgadmin` (port 5050), `backend` (port 8000) |
| `.env.example` | All env vars documented |
| `.gitignore` | Python / Node / Flutter / Docker ignores |
| `Makefile` | `up/down/logs/migrate/seed/shell-be/test-be` |
| `backend/Dockerfile` | python:3.11-slim + Poetry |
| `backend/pyproject.toml` | FastAPI, SQLAlchemy, asyncpg, Alembic, Pydantic v2, python-jose, passlib |
| `backend/alembic.ini` | Alembic config, `script_location = migrations` |

### Module 1 — Auth + RBAC
| File | Description |
|------|-------------|
| `app/core/config.py` | Pydantic Settings (DATABASE_URL, JWT_*, CORS_ORIGINS) |
| `app/core/database.py` | Async engine, sessionmaker, `get_db()` dependency |
| `app/core/security.py` | `hash_password`, `verify_password`, `create_access_token`, `create_refresh_token`, `verify_token` |
| `app/core/dependencies.py` | `get_current_user`, `require_permission(*perms)`, `require_role(*roles)` |
| `app/middleware/logging_middleware.py` | Request/response logger, `X-Process-Time` header |
| `app/main.py` | App factory: CORS, Logging middleware, exception handlers, API router |
| `app/models/base.py` | `Base`, `BaseModel` (UUID PK, created_at, updated_at, soft-delete fields) |
| `app/models/user.py` | `Permission`, `Role`, `User`, `RefreshToken`, `role_permissions` table |
| `app/repositories/base.py` | `BaseRepository[T]`: get_by_id, get_all, create, update, soft_delete, exists |
| `app/repositories/user_repo.py` | `UserRepository`, `RoleRepository` |
| `app/schemas/auth.py` | LoginRequest, RegisterRequest, TokenResponse, UserOut, etc. |
| `app/services/auth_service.py` | login, register, refresh_tokens, logout, get_me, update_profile, change_password |
| `app/api/v1/auth.py` | 7 endpoints (see table below) |
| `app/utils/exceptions.py` | AppException hierarchy: Not Found, Bad Request, Unauthorized, Forbidden, Conflict |
| `app/utils/responses.py` | `success_response()`, `paginated_response()` |
| `app/utils/pagination.py` | `PaginationParams` dependency (page, page_size, search, sort_by, order) |
| `migrations/versions/001_initial_schema.py` | roles, permissions, role_permissions, users, refresh_tokens |
| `seeds/seed_admin.py` | Creates all 22 permissions + ADMIN/STAFF roles + admin user + Guest customer |
| `postman/MiniPOS_Auth.postman_collection.json` | 7 requests, auto-saves tokens |

**Auth API Endpoints:**
```
POST   /api/v1/auth/login
POST   /api/v1/auth/register         [ADMIN only]
POST   /api/v1/auth/refresh
POST   /api/v1/auth/logout
GET    /api/v1/auth/me
PATCH  /api/v1/auth/me
PATCH  /api/v1/auth/me/password
```

### Module 2 — Product & Category
| File | Description |
|------|-------------|
| `app/models/product.py` | `Category` (self-referential tree), `Product` |
| `app/schemas/product.py` | CategoryCreate/Update/Out (self-ref, model_rebuild), ProductCreate/Update/Out/ListOut |
| `app/repositories/category_repo.py` | get_all_with_children, get_roots, get_by_name, get_with_children |
| `app/repositories/product_repo.py` | get_by_sku, get_by_barcode, search (ilike), get_all_for_export |
| `app/services/category_service.py` | Tree builder (Python-side), CRUD, null-out products on category delete |
| `app/services/product_service.py` | `_generate_sku()` → `PRD-XXXXXX`, CRUD, export_csv |
| `app/api/v1/categories.py` | 5 endpoints |
| `app/api/v1/products.py` | 10 endpoints (including supplier link sub-routes) |
| `migrations/versions/002_product_category.py` | categories, products tables |
| `postman/MiniPOS_Products.postman_collection.json` | Categories (5) + Products (8) requests |

**Product/Category API Endpoints:**
```
GET    /api/v1/categories              [products:read]
GET    /api/v1/categories/{id}         [products:read]
POST   /api/v1/categories              [products:write]
PATCH  /api/v1/categories/{id}         [products:write]
DELETE /api/v1/categories/{id}         [products:delete]

GET    /api/v1/products                [products:read]  + ?search, page, page_size
GET    /api/v1/products/export         [products:read]  → CSV download
GET    /api/v1/products/{id}           [products:read]
POST   /api/v1/products                [products:write]
PATCH  /api/v1/products/{id}           [products:write]
DELETE /api/v1/products/{id}           [products:delete]
GET    /api/v1/products/{id}/suppliers [products:read]
POST   /api/v1/products/{id}/suppliers [products:write]
DELETE /api/v1/products/{id}/suppliers/{sid} [products:write]
```

### Module 3 — Supplier
| File | Description |
|------|-------------|
| `app/models/supplier.py` | `Supplier`, `ProductSupplier` (composite PK, supply_price, is_primary) |
| `app/schemas/supplier.py` | SupplierCreate/Update/ListOut/DetailOut, ProductSupplierLink |
| `app/repositories/supplier_repo.py` | search, get_with_products, get_product_supplier_link, upsert link |
| `app/services/supplier_service.py` | CRUD + link_supplier, unlink_supplier, get_product_suppliers |
| `app/api/v1/suppliers.py` | 6 endpoints |
| `migrations/versions/003_supplier.py` | suppliers, product_suppliers tables |
| `postman/MiniPOS_Suppliers.postman_collection.json` | Suppliers (5) + Links (3) requests |

**Supplier API Endpoints:**
```
GET    /api/v1/suppliers               [suppliers:read]
GET    /api/v1/suppliers/{id}          [suppliers:read]
GET    /api/v1/suppliers/{id}/products [suppliers:read]
POST   /api/v1/suppliers               [suppliers:write]
PATCH  /api/v1/suppliers/{id}          [suppliers:write]
DELETE /api/v1/suppliers/{id}          [suppliers:delete]
```

### Module 4 — Customer + Loyalty
| File | Description |
|------|-------------|
| `app/models/customer.py` | `Customer` with PostgreSQL ENUM `customer_group_enum` (REGULAR/VIP/WHOLESALE) |
| `app/schemas/customer.py` | CustomerCreate/Update (phone regex, group validator), LoyaltyAdjust, CustomerListOut/DetailOut |
| `app/repositories/customer_repo.py` | get_by_phone, get_guest, search, add_spending (VIP auto-upgrade), adjust_loyalty (clamped ≥0) |
| `app/services/customer_service.py` | CRUD (guest protected from delete), adjust_loyalty, get_receipts (stub) |
| `app/api/v1/customers.py` | 8 endpoints |
| `migrations/versions/004_customer.py` | Creates `customer_group_enum` ENUM type then customers table |
| Seed update | `seeds/seed_admin.py` also creates Guest customer (phone=0000000000, is_guest=True) |
| `postman/MiniPOS_Customers.postman_collection.json` | Customers (7) + Loyalty (2) requests |

**Customer API Endpoints:**
```
GET    /api/v1/customers               [customers:read]  + ?search, page, page_size, customer_group
GET    /api/v1/customers/guest         [customers:read]
GET    /api/v1/customers/{id}          [customers:read]
GET    /api/v1/customers/{id}/receipts [customers:read]  (stub — returns empty until Receipt module)
POST   /api/v1/customers               [customers:write]
PATCH  /api/v1/customers/{id}          [customers:write]
DELETE /api/v1/customers/{id}          [customers:delete]
PATCH  /api/v1/customers/{id}/loyalty  [customers:write]
```

---

## Migration Chain

```
001_initial_schema   → roles, permissions, role_permissions, users, refresh_tokens
002_product_category → categories, products
003_supplier         → suppliers, product_suppliers
004_customer         → customer_group_enum (ENUM), customers
005_inventory        → adjustment_type_enum (ENUM), inventory, stock_adjustments ✅
006_receipt          → [PENDING]
```

---

## Permission Catalogue (22 permissions in seed)

| Feature    | Actions |
|------------|---------|
| users      | read, write, delete |
| products   | read, write, delete |
| categories | read, write, delete |
| suppliers  | read, write, delete |
| customers  | read, write, delete |
| inventory  | read, write |
| receipts   | read, write, refund |
| reports    | read |

**STAFF role** gets: `products:read`, `categories:read`, `suppliers:read`, `customers:read`, `customers:write`, `inventory:read`, `receipts:read`, `receipts:write`

---

## Key Design Decisions

| Decision | Choice |
|----------|--------|
| Primary keys | UUID v4 via PostgreSQL UUID type |
| Monetary values | `DECIMAL(12, 2)` — never `float` |
| Soft deletes | `is_deleted=True` + `deleted_at` on all `BaseModel` tables |
| ENUM types | PostgreSQL native ENUM (created/dropped in migration) |
| Token strategy | Access (30 min) + Refresh (7 days); rotation on refresh; revoke all on password change |
| Loyalty system | 1 point per 10,000 VND; VIP auto-upgrade at 5,000,000 VND total_spent |
| SKU format | Auto-generated `PRD-XXXXXX` (6 random uppercase alphanumeric) |
| Receipt number | `REC-YYYYMMDD-XXXX` (to be implemented) |
| Category tree | Adjacency list, Python-side tree builder (no recursive SQL) |
| Response format | `{"data": ..., "message": "...", "status_code": ...}` |
| Paginated response | `{"data": [], "pagination": {page, page_size, total, total_pages}}` |

---

## Pending Modules ⬜

### Module 5 — Inventory Management
**Goal**: Track stock per product, audit all changes.

**Models to create:**
```python
# app/models/inventory.py
class Inventory(BaseModel):
    product_id: UUID (unique FK → products.id)
    quantity: int (default 0, check >= 0)
    low_stock_threshold: int (default 10)
    last_adjusted_at: datetime

class StockAdjustment(Base):  # NOT BaseModel — immutable audit log
    id: UUID
    product_id: FK → products.id
    adjustment_type: ENUM ("IN", "OUT", "ADJUSTMENT", "SALE", "REFUND", "INITIAL")
    quantity: int  # positive = add, negative = deduct
    quantity_before: int
    quantity_after: int
    reason: str (optional)
    reference_id: UUID (optional — links to receipt)
    created_by: FK → users.id
    created_at: datetime
```

**API Endpoints (planned):**
```
GET    /api/v1/inventory                      [inventory:read]   list all with low_stock flag
GET    /api/v1/inventory/low-stock            [inventory:read]   items below threshold
GET    /api/v1/inventory/{product_id}         [inventory:read]   single product stock
POST   /api/v1/inventory/adjust               [inventory:write]  manual adjustment
GET    /api/v1/inventory/{product_id}/history [inventory:read]   audit trail
POST   /api/v1/inventory/stock-take           [inventory:write]  bulk set quantities
```

**Business rules:**
- Inventory row auto-created when a product is created (quantity=0)
- Stock cannot go below 0 (raise `BadRequestException`)
- Every stock change creates a `StockAdjustment` audit record
- `SALE` and `REFUND` types triggered by Receipt module (not manual)
- Migration: `005_inventory.py`
- Postman: `MiniPOS_Inventory.postman_collection.json`

---

### Module 6 — Payment & Receipt
**Goal**: Core POS transaction — create sale, collect payment, update inventory + customer stats.

**Models to create:**
```python
# app/models/receipt.py
class Receipt(BaseModel):
    receipt_number: str (unique, auto: REC-YYYYMMDD-XXXX)
    customer_id: FK → customers.id (default = Guest)
    subtotal: Decimal(12,2)
    discount_amount: Decimal(12,2) default 0
    tax_amount: Decimal(12,2) default 0
    final_amount: Decimal(12,2)
    amount_paid: Decimal(12,2)
    change_given: Decimal(12,2)
    payment_method: ENUM ("CASH", "CARD", "TRANSFER", "MIXED")
    payment_status: ENUM ("PENDING", "PAID", "REFUNDED", "PARTIAL")
    notes: str (optional)
    created_by: FK → users.id
    items: relationship → ReceiptItem[]

class ReceiptItem(Base):
    id: UUID
    receipt_id: FK → receipts.id
    product_id: FK → products.id
    product_name: str (snapshot at sale time)
    product_sku: str (snapshot)
    unit_price: Decimal(12,2) (snapshot)
    quantity: int
    discount: Decimal(12,2) default 0
    subtotal: Decimal(12,2)

class PaymentTransaction(Base):
    id: UUID
    receipt_id: FK → receipts.id
    amount: Decimal(12,2)
    payment_method: ENUM (same)
    transaction_ref: str (optional, for card/transfer)
    status: ENUM ("SUCCESS", "FAILED", "PENDING")
    paid_at: datetime
```

**API Endpoints (planned):**
```
POST   /api/v1/receipts                [receipts:write]  create sale (atomic)
GET    /api/v1/receipts                [receipts:read]   list with filters
GET    /api/v1/receipts/{id}           [receipts:read]   detail with items
POST   /api/v1/receipts/{id}/refund    [receipts:refund] full/partial refund
GET    /api/v1/receipts/{id}/print     [receipts:read]   print-ready JSON
```

**Business rules (atomic transaction):**
1. Validate all items have sufficient stock
2. Deduct inventory per item → create `StockAdjustment` (type=SALE)
3. Create `Receipt` + `ReceiptItem` rows
4. Create `PaymentTransaction` rows
5. Call `customer_repo.add_spending(customer_id, final_amount)` → triggers VIP check
6. Add loyalty points: `floor(final_amount / 10000)` points to customer
7. If any step fails → full rollback
8. Refund flow: restore stock (REFUND type), deduct from total_spent, remove loyalty points
- Migration: `006_receipt.py`
- Postman: `MiniPOS_Receipts.postman_collection.json`

---

## How to Resume

### Start Docker
```bash
make up
# or
docker compose up -d
```

### Run migrations
```bash
make migrate
# or
docker compose exec backend alembic upgrade head
```

### Run seed
```bash
make seed
# or
docker compose exec backend python seeds/seed_admin.py
```

### Default credentials
```
URL      : http://localhost:8000
Admin    : admin / 123456
pgAdmin  : http://localhost:5050  (see .env for email/password)
API docs : http://localhost:8000/docs
```

### Next command to build
```
Start Module 5: Inventory Management
Files needed:
  - backend/app/models/inventory.py
  - backend/app/schemas/inventory.py
  - backend/app/repositories/inventory_repo.py
  - backend/app/services/inventory_service.py
  - backend/app/api/v1/inventory.py
  - backend/migrations/versions/005_inventory.py
  - postman/MiniPOS_Inventory.postman_collection.json
  - Update app/api/v1/__init__.py to include inventory router
  - Update app/models/__init__.py to include Inventory, StockAdjustment
```

---

## File Tree (Backend)

```
backend/
├── Dockerfile
├── pyproject.toml
├── alembic.ini
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── security.py
│   │   └── dependencies.py
│   ├── middleware/
│   │   └── logging_middleware.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── user.py
│   │   ├── product.py
│   │   ├── supplier.py
│   │   └── customer.py
│   ├── repositories/
│   │   ├── base.py
│   │   ├── user_repo.py
│   │   ├── category_repo.py
│   │   ├── product_repo.py
│   │   ├── supplier_repo.py
│   │   └── customer_repo.py
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── product.py
│   │   ├── supplier.py
│   │   └── customer.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── category_service.py
│   │   ├── product_service.py
│   │   ├── supplier_service.py
│   │   └── customer_service.py
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── auth.py
│   │       ├── categories.py
│   │       ├── products.py
│   │       ├── suppliers.py
│   │       └── customers.py
│   └── utils/
│       ├── exceptions.py
│       ├── responses.py
│       └── pagination.py
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 001_initial_schema.py
│       ├── 002_product_category.py
│       ├── 003_supplier.py
│       └── 004_customer.py
├── seeds/
│   └── seed_admin.py
└── tests/
    └── conftest.py

postman/
├── MiniPOS_Auth.postman_collection.json
├── MiniPOS_Products.postman_collection.json
├── MiniPOS_Suppliers.postman_collection.json
└── MiniPOS_Customers.postman_collection.json
```
