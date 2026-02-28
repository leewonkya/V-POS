# MiniPOS — Backend Development Progress

> Last updated: 2026-02-28
> Purpose: Track backend build state across sessions.

---

## Project Overview

**MiniPOS** — lightweight POS/ERP system (KiotViet-inspired), solo learning project.

| Layer      | Technology |
|------------|------------|
| Backend    | Python 3.11 / FastAPI / SQLAlchemy 2.0 async |
| Database   | PostgreSQL 16 |
| Migrations | Alembic (async) |
| Auth       | JWT (python-jose) + passlib bcrypt |
| DevOps     | Docker Compose + pgAdmin 4 |
| Testing    | pytest-asyncio + httpx |
| Packages   | Poetry |

---

## Completed Modules ✅

### Module 0 — Docker + Scaffolding
| File | Description |
|------|-------------|
| `docker-compose.yml` | Services: `db` (postgres:16), `pgadmin` (port 5050), `backend` (port 8000) |
| `.env.example` | All env vars documented |
| `Makefile` | `up/down/logs/migrate/seed/shell-be/test-be/lint-be` |
| `backend/Dockerfile` | python:3.11-slim + Poetry |
| `backend/pyproject.toml` | FastAPI, SQLAlchemy, asyncpg, Alembic, Pydantic v2, python-jose, passlib |

### Module 1 — Auth + RBAC
| File | Description |
|------|-------------|
| `app/core/config.py` | Pydantic Settings (DATABASE_URL, JWT_*, CORS_ORIGINS) |
| `app/core/database.py` | Async engine, sessionmaker, `get_db()` dependency |
| `app/core/security.py` | hash/verify password, create/verify access+refresh tokens |
| `app/core/dependencies.py` | `get_current_user`, `require_permission()`, `require_role()` |
| `app/models/user.py` | `Permission`, `Role`, `User`, `RefreshToken`, `role_permissions` |
| `app/repositories/user_repo.py` | `UserRepository`, `RoleRepository` |
| `app/services/auth_service.py` | login, register, refresh, logout, get_me, update_profile, change_password |
| `app/api/v1/auth.py` | 7 endpoints |
| `migrations/versions/001_initial_schema.py` | roles, permissions, role_permissions, users, refresh_tokens |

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
| `app/models/product.py` | `Category` (self-referential tree), `Product`; now has `inventories` (List) + `variants` relationships |
| `app/schemas/product.py` | CategoryCreate/Update/Out, ProductCreate/Update/Out/ListOut |
| `app/repositories/category_repo.py` | get_all_with_children, get_roots, get_by_name |
| `app/repositories/product_repo.py` | get_by_sku, get_by_barcode, search (ilike), get_all_for_export |
| `app/services/product_service.py` | `_generate_sku()` → `PRD-XXXXXX`, CRUD, export_csv |
| `app/api/v1/products.py` | 14 endpoints (base + supplier links + variant sub-routes) |
| `migrations/versions/002_product_category.py` | categories, products tables |

```
GET    /api/v1/categories
GET    /api/v1/categories/{id}
POST   /api/v1/categories              [categories:write]
PATCH  /api/v1/categories/{id}         [categories:write]
DELETE /api/v1/categories/{id}         [categories:delete]

GET    /api/v1/products                ?search, page, page_size, category_id, is_active
GET    /api/v1/products/export         → CSV download
GET    /api/v1/products/{id}
POST   /api/v1/products                [products:write]
PATCH  /api/v1/products/{id}           [products:write]
DELETE /api/v1/products/{id}           [products:delete]
GET    /api/v1/products/{id}/suppliers
POST   /api/v1/products/{id}/suppliers [products:write]
DELETE /api/v1/products/{id}/suppliers/{sid} [products:write]
GET    /api/v1/products/{id}/variants
POST   /api/v1/products/{id}/variants  [products:write]  ← NEW (migration 007)
PATCH  /api/v1/products/{id}/variants/{vid} [products:write]
DELETE /api/v1/products/{id}/variants/{vid} [products:delete]
```

### Module 3 — Supplier
| File | Description |
|------|-------------|
| `app/models/supplier.py` | `Supplier`, `ProductSupplier` (composite PK) |
| `app/services/supplier_service.py` | CRUD + link/unlink supplier |
| `migrations/versions/003_supplier.py` | suppliers, product_suppliers |

```
GET    /api/v1/suppliers
GET    /api/v1/suppliers/{id}
GET    /api/v1/suppliers/{id}/products
POST   /api/v1/suppliers               [suppliers:write]
PATCH  /api/v1/suppliers/{id}          [suppliers:write]
DELETE /api/v1/suppliers/{id}          [suppliers:delete]
```

### Module 4 — Customer + Loyalty
| File | Description |
|------|-------------|
| `app/models/customer.py` | `Customer` with `customer_group_enum` (REGULAR/VIP/WHOLESALE) |
| `app/repositories/customer_repo.py` | get_by_phone, get_guest, search, add_spending (VIP auto-upgrade) |
| `migrations/versions/004_customer.py` | customer_group_enum ENUM + customers table |

```
GET    /api/v1/customers               ?search, page, page_size, customer_group
GET    /api/v1/customers/guest
GET    /api/v1/customers/{id}
GET    /api/v1/customers/{id}/receipts
POST   /api/v1/customers               [customers:write]
PATCH  /api/v1/customers/{id}          [customers:write]
DELETE /api/v1/customers/{id}          [customers:delete]
PATCH  /api/v1/customers/{id}/loyalty  [customers:write]
```

### Module 5 — Inventory Management ✅
| File | Description |
|------|-------------|
| `app/models/inventory.py` | `Inventory` (per product+variant), `StockAdjustment` (immutable audit log) |
| `app/repositories/inventory_repo.py` | `get_by_product_id(variant_id=None)`, list_all, set_quantity, adjust_quantity; `StockAdjustmentRepository` |
| `app/services/inventory_service.py` | list, get_by_product, adjust, stock_take, update_threshold, `ensure_inventory`, `deduct_stock`, `restore_stock` |
| `app/api/v1/inventory.py` | 7 endpoints |
| `migrations/versions/005_inventory.py` | adjustment_type_enum ENUM + inventory + stock_adjustments |

```
GET    /api/v1/inventory               ?search, page, page_size, low_stock_only
GET    /api/v1/inventory/low-stock
GET    /api/v1/inventory/{product_id}
GET    /api/v1/inventory/{product_id}/history
PATCH  /api/v1/inventory/{product_id}/threshold  [inventory:write]
POST   /api/v1/inventory/adjust                  [inventory:write]
POST   /api/v1/inventory/stock-take              [inventory:write]
```

### Module 6 — Payment & Receipt ✅
| File | Description |
|------|-------------|
| `app/models/receipt.py` | `Receipt`, `ReceiptItem` (now has variant_id + variant_name), `PaymentTransaction` |
| `app/repositories/receipt_repo.py` | `ReceiptRepository` (next_receipt_number, list_receipts, get_with_detail, daily_summary), `ReceiptItemRepository`, `PaymentTransactionRepository` |
| `app/services/receipt_service.py` | Atomic sale (variant-aware), full refund, daily_summary, export_csv, get_print_data |
| `app/api/v1/receipts.py` | 7 endpoints |
| `migrations/versions/006_receipt.py` | payment_method_enum + payment_status_enum + receipts + receipt_items + payment_transactions |

```
POST   /api/v1/receipts                [receipts:write]  atomic sale (variant_id supported)
GET    /api/v1/receipts                ?search, page, customer_id, payment_status, date_from, date_to
GET    /api/v1/receipts/daily-summary  ?date
GET    /api/v1/receipts/export         ?filters → CSV
GET    /api/v1/receipts/{id}
POST   /api/v1/receipts/{id}/refund    [receipts:refund]
GET    /api/v1/receipts/{id}/print
```

### Module 7 — Unit Catalog ✅ (migration 007)
| File | Description |
|------|-------------|
| `app/models/unit.py` | `Unit` model — managed name catalog |
| `app/repositories/unit_repo.py` | `get_by_name`, `list_active` |
| `app/services/unit_service.py` | CRUD with unique-name validation |
| `app/api/v1/units.py` | 4 endpoints |

```
GET    /api/v1/units                   [units:read]   list all active
POST   /api/v1/units                   [units:write]
PATCH  /api/v1/units/{id}              [units:write]
DELETE /api/v1/units/{id}              [units:write]
```

Seeded defaults (8): `PCS, KG, BOX, LITER, METER, PACK, DOZEN, SET`

### Module 8 — Product Variants ✅ (migration 007)
| File | Description |
|------|-------------|
| `app/models/variant.py` | `ProductVariant` — JSONB attributes, own SKU/price/unit (NULL=inherit), soft-delete |
| `app/repositories/variant_repo.py` | `get_by_product`, `sku_exists` |
| `app/services/variant_service.py` | CRUD + auto-SKU (`{parent}-XXXX`) + auto-creates Inventory row on create |
| Migration 007 additions | `product_variants` table; `variant_id` added to `inventory`, `stock_adjustments`, `receipt_items` |

**Inventory is now variant-aware:**
- `Inventory.variant_id` nullable FK: `NULL` = base product stock, non-NULL = variant stock
- Partial unique indexes: `UNIQUE(product_id) WHERE variant_id IS NULL` + `UNIQUE(variant_id) WHERE variant_id IS NOT NULL`
- `InventoryService.deduct_stock/restore_stock` accept optional `variant_id`
- `SaleItemIn.variant_id` optional — resolves variant price and deducts variant stock
- `ReceiptItem` snapshots `variant_id` + `variant_name` at sale time

---

## Migration Chain

```
001_initial_schema   → roles, permissions, role_permissions, users, refresh_tokens
002_product_category → categories, products
003_supplier         → suppliers, product_suppliers
004_customer         → customer_group_enum (ENUM), customers
005_inventory        → adjustment_type_enum (ENUM), inventory, stock_adjustments
006_receipt          → payment_method_enum + payment_status_enum; receipts, receipt_items, payment_transactions
007_unit_and_variants → units; product_variants; variant_id on inventory/stock_adjustments/receipt_items
008_variant_types    → variant_types; variant_type_values
```

---

## Permission Catalogue (24 permissions in seed)

| Feature    | Actions              | STAFF gets |
|------------|----------------------|------------|
| users      | read, write, delete  | —          |
| products   | read, write, delete  | read       |
| categories | read, write, delete  | read       |
| suppliers  | read, write, delete  | read       |
| customers  | read, write, delete  | read, write |
| inventory  | read, write          | read       |
| receipts   | read, write, refund  | read, write |
| reports    | read                 | —          |
| units      | read, write          | read       |

---

## Key Design Decisions

| Decision | Choice |
|----------|--------|
| Primary keys | UUID v4 via PostgreSQL UUID type |
| Monetary values | `DECIMAL(12, 2)` — never `float` |
| Soft deletes | `is_deleted=True` + `deleted_at` on all `BaseModel` tables |
| ENUM types | PostgreSQL native ENUM (created/dropped in migration) |
| Token strategy | Access (30 min) + Refresh (7 days); rotation on refresh |
| Loyalty system | 1 point per 10,000 VND; VIP auto-upgrade at 5,000,000 VND `total_spent` |
| SKU format | Auto-generated `PRD-XXXXXX` (6 random uppercase alphanum) |
| Variant SKU | Auto-generated `{parent_sku}-XXXX` (4 random chars) |
| Receipt number | `REC-YYYYMMDD-XXXX` (padded sequence per day) |
| Variant attributes | JSONB map — `{"SIZE": "L", "COLOR": "RED"}` |
| Response format | `{"data": ..., "message": "...", "status_code": ...}` |
| Paginated response | `{"data": [], "pagination": {page, page_size, total, total_pages}}` |

---

### Module 9 — Variant Types ✅ (migration 008)

| File | Description |
|------|-------------|
| `app/models/variant_type.py` | `VariantType` + `VariantTypeValue` with `values` relationship |
| `app/repositories/variant_type_repo.py` | `get_by_code`, `list_active`, `list_all`, `get_active_map`; `VariantTypeValueRepository` |
| `app/services/variant_type_service.py` | Full CRUD for types + values; `build_variant_schema()` helper |
| `app/api/v1/variant_types.py` | 8 endpoints under `/variant-types` |
| `migrations/versions/008_variant_types.py` | `variant_types` + `variant_type_values` tables |

**API Endpoints:**
```
GET    /api/v1/variant-types                            ?active_only
POST   /api/v1/variant-types                            [products:write]
PATCH  /api/v1/variant-types/{id}                       [products:write]
DELETE /api/v1/variant-types/{id}                       [products:write]
GET    /api/v1/variant-types/{id}/values
POST   /api/v1/variant-types/{id}/values                [products:write]
PATCH  /api/v1/variant-types/{id}/values/{value_id}     [products:write]
DELETE /api/v1/variant-types/{id}/values/{value_id}     [products:write]
```

**Product enhancement:**
```
GET /api/v1/products/{id}?include=variants,variant_schema
```

**Variant attribute validation:**
- Each `attributes` key must match an active `variant_type.code`
- For `input_type=select`, value must exist in that type's active `variant_type_values`

---

## Pending / Suggested Next Tasks ⬜

1. **Auth flow in FE** — login page, JWT storage, protected routes, token refresh
2. **Dashboard real data** — wire mock hooks to `/receipts/daily-summary` + `/inventory?low_stock_only=true`
3. **Product variant builder UI** — consume `GET /products/{id}?include=variants,variant_schema`
4. **Inventory per-variant display** — FE table shows variant rows alongside base product rows
5. **POS receipt variant support** — `SaleItemIn.variant_id` in the receipt create form

---

## How to Resume

```bash
make up          # Start Docker (db + pgadmin + backend)
make migrate     # alembic upgrade head
make seed        # Permissions + admin user + Guest + Units
```

Default credentials:
```
API docs : http://localhost:8000/docs
Admin    : admin / 123456
pgAdmin  : http://localhost:5050
```

---

## File Tree (Backend — current)

```
backend/
├── app/
│   ├── models/
│   │   ├── __init__.py       ← registers all models for Alembic
│   │   ├── base.py
│   │   ├── user.py
│   │   ├── product.py        ← inventories (List) + variants relationships
│   │   ├── supplier.py
│   │   ├── customer.py
│   │   ├── inventory.py      ← variant_id on Inventory + StockAdjustment
│   │   ├── receipt.py        ← variant_id + variant_name on ReceiptItem
│   │   ├── unit.py           ← 007
│   │   ├── variant.py        ← 007 (ProductVariant)
│   │   └── variant_type.py   ← 008 (VariantType, VariantTypeValue)
│   ├── repositories/
│   │   ├── base.py
│   │   ├── user_repo.py
│   │   ├── category_repo.py
│   │   ├── product_repo.py
│   │   ├── supplier_repo.py
│   │   ├── customer_repo.py
│   │   ├── inventory_repo.py     ← get_by_product_id(variant_id=None)
│   │   ├── receipt_repo.py
│   │   ├── unit_repo.py          ← 007
│   │   ├── variant_repo.py       ← 007
│   │   └── variant_type_repo.py  ← 008
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── product.py
│   │   ├── supplier.py
│   │   ├── customer.py
│   │   ├── inventory.py
│   │   ├── receipt.py            ← SaleItemIn.variant_id optional
│   │   ├── unit.py               ← 007
│   │   ├── variant.py            ← 007
│   │   └── variant_type.py       ← 008
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── category_service.py
│   │   ├── product_service.py    ← get_by_id(include=...) for variant_schema
│   │   ├── supplier_service.py
│   │   ├── customer_service.py
│   │   ├── inventory_service.py  ← deduct/restore_stock accept variant_id
│   │   ├── receipt_service.py    ← variant-aware sale + refund
│   │   ├── unit_service.py       ← 007
│   │   ├── variant_service.py    ← 007 + attribute validation via 008 types
│   │   └── variant_type_service.py ← 008
│   └── api/v1/
│       ├── __init__.py           ← units + variant_types routers registered
│       ├── auth.py
│       ├── categories.py
│       ├── products.py       ← variant sub-routes added
│       ├── suppliers.py
│       ├── customers.py
│       ├── inventory.py
│       ├── receipts.py
│       ├── units.py              ← 007
│       └── variant_types.py      ← 008
├── migrations/versions/
│   ├── 001_initial_schema.py
│   ├── 002_product_category.py
│   ├── 003_supplier.py
│   ├── 004_customer.py
│   ├── 005_inventory.py
│   ├── 006_receipt.py
│   ├── 007_unit_and_variants.py
│   └── 008_variant_types.py
└── seeds/
    └── seed_admin.py         ← units:read/write perms + 8 default units seeded
```
