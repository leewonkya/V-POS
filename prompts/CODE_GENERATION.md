# Code Generation Prompts — MiniPOS

> Use these prompts to generate code for each module. Copy the relevant prompt and paste it into your AI agent. Always load `SYSTEM_PROMPT.md` as context first.

---

## How to Use

1. **Always provide SYSTEM_PROMPT.md as context first** (project rules, structure, conventions)
2. Copy the relevant module prompt below
3. Paste into your AI agent
4. Review generated code before committing
5. Run tests after each generation

---

## 0. Project Scaffolding

### 0.1 — Backend Scaffolding

```
Using the project structure and conventions from SYSTEM_PROMPT.md, scaffold the FastAPI backend project:

1. Initialize Poetry project with these dependencies:
   - fastapi, uvicorn[standard], sqlalchemy[asyncio], asyncpg, alembic
   - pydantic, pydantic-settings, python-jose[cryptography], passlib[bcrypt]
   - python-dotenv, python-multipart, httpx

2. Create the following core files:
   - app/main.py — FastAPI app with CORS, lifespan event for DB, router includes
   - app/core/config.py — Pydantic BaseSettings loading from .env
   - app/core/database.py — Async SQLAlchemy engine, async session factory, get_db dependency
   - app/core/security.py — JWT create/verify token, password hash/verify using passlib
   - app/core/dependencies.py — get_current_user dependency using JWT
   - app/models/base.py — Base SQLAlchemy model with id (UUID), created_at, updated_at, is_deleted, deleted_at
   - app/repositories/base.py — Generic async BaseRepository[T] with: get_by_id, get_all (paginated), create, update, soft_delete
   - app/schemas/common.py — PaginationParams, PaginatedResponse, StandardResponse schemas
   - app/utils/exceptions.py — Custom exceptions (NotFound, BadRequest, Unauthorized) + handlers

3. Create .env.example with all required variables
4. Create Dockerfile for the backend
5. Create docker-compose.yml with: FastAPI app, PostgreSQL 16, pgAdmin (optional)
6. Initialize Alembic with async config pointing to the database

Make sure everything is fully async and type-annotated.
```

### 0.2 — Frontend Scaffolding

```
Using the project structure from SYSTEM_PROMPT.md, scaffold the React frontend:

1. Create Vite + React + TypeScript project
2. Install and configure:
   - tailwindcss, @tailwindcss/forms
   - shadcn/ui (init with default config)
   - zustand (for UI state)
   - @tanstack/react-query (for server state)
   - axios (API client)
   - react-router-dom v6
   - react-hook-form + @hookform/resolvers + zod
   - lucide-react (icons)

3. Create base structure:
   - src/api/client.ts — Axios instance with base URL, JWT interceptor, refresh token logic
   - src/api/types.ts — Generic API response types matching backend format
   - src/stores/ui-store.ts — Zustand store for sidebar, theme, modals
   - src/layouts/DashboardLayout.tsx — Sidebar + Header + Main content area
   - src/routes/index.tsx — Route definitions with lazy loading
   - src/lib/utils.ts — cn() helper, formatCurrency(), formatDate()

4. Set up Shadcn components: Button, Input, Table, Dialog, Select, Badge, Card, Dropdown Menu, Toast
5. Create a responsive sidebar with navigation links for all modules
6. Add dark mode support via Tailwind

Keep all components strictly typed with TypeScript. No "any" types.
```

### 0.3 — Mobile Scaffolding

```
Using the project structure from SYSTEM_PROMPT.md, scaffold the Flutter mobile app:

1. Create Flutter project targeting iOS and Android
2. Add dependencies: dio, riverpod/flutter_riverpod, go_router, freezed, json_serializable, build_runner
3. Create base structure:
   - lib/core/api_client.dart — Dio instance with JWT interceptor
   - lib/core/theme.dart — App theme with light/dark mode
   - lib/core/router.dart — GoRouter configuration
   - lib/models/ — Base model classes
   - lib/providers/ — Riverpod providers
   - lib/repositories/ — Base repository for API calls
   - lib/screens/ — Placeholder screens for each module
   - lib/widgets/ — Common widgets (loading, error, empty state)

Keep it clean architecture. All models should be immutable using freezed.
```

---

## 1. Authentication Module

```
Build the Authentication module for MiniPOS backend following SYSTEM_PROMPT.md conventions.

Requirements:
- User model: id, email, password_hash, full_name, role (ADMIN/STAFF), is_active, last_login
- Endpoints:
  - POST /api/v1/auth/register — Register new user (admin only)
  - POST /api/v1/auth/login — Login, return access_token + refresh_token
  - POST /api/v1/auth/refresh — Refresh access token
  - POST /api/v1/auth/logout — Invalidate refresh token
  - GET /api/v1/auth/me — Get current user profile
  - PATCH /api/v1/auth/me — Update profile (name, password)

Create these files:
1. app/models/user.py — SQLAlchemy User model
2. app/schemas/auth.py — LoginRequest, RegisterRequest, TokenResponse, UserResponse
3. app/repositories/user_repo.py — UserRepository extending BaseRepository
4. app/services/auth_service.py — AuthService with login, register, refresh logic
5. app/api/v1/auth.py — Auth router with all endpoints

Business rules:
- Password minimum 8 characters, must be hashed with bcrypt
- Access token expires in 30 minutes, refresh token in 7 days
- Store refresh tokens in DB for revocation
- Role-based access: create a `require_role(role)` dependency
- Rate limit login attempts (track in-memory for now)

Generate Alembic migration for the user table.
```

---

## 2. Product Management Module

```
Build the Product Management module for MiniPOS following SYSTEM_PROMPT.md conventions.

Requirements:
- Category model: id, name, description, parent_id (self-referencing for subcategories)
- Product model: id, name, sku (unique), barcode, description, category_id, cost_price, selling_price, image_url, unit (PCS/KG/BOX/etc), is_active
- Product-Supplier relationship: many-to-many via product_suppliers table (product_id, supplier_id, supply_price)

Endpoints:
  Categories:
  - GET /api/v1/categories — List all (tree structure)
  - POST /api/v1/categories — Create
  - PATCH /api/v1/categories/{id} — Update
  - DELETE /api/v1/categories/{id} — Soft delete

  Products:
  - GET /api/v1/products — List with pagination, search, filter by category
  - GET /api/v1/products/{id} — Detail with category and suppliers info
  - POST /api/v1/products — Create
  - PATCH /api/v1/products/{id} — Update
  - DELETE /api/v1/products/{id} — Soft delete
  - POST /api/v1/products/{id}/suppliers — Link supplier to product
  - GET /api/v1/products/export — Export products to CSV

Create all layers: models, schemas, repositories, services, routers.
Generate Alembic migration.

Business rules:
- SKU must be unique and auto-generated if not provided (format: PRD-XXXXXX)
- Selling price must be >= cost price (warn, don't block)
- Deleting a category should NOT delete products — set category_id to null
- Search should work on name, SKU, and barcode
```

---

## 3. Supplier Management Module

```
Build the Supplier Management module for MiniPOS following SYSTEM_PROMPT.md conventions.

Requirements:
- Supplier model: id, name, contact_person, phone, email, address, tax_code, notes, is_active
- Linked to products via product_suppliers table (already created in Product module)

Endpoints:
  - GET /api/v1/suppliers — List with pagination, search by name/phone
  - GET /api/v1/suppliers/{id} — Detail with linked products
  - POST /api/v1/suppliers — Create
  - PATCH /api/v1/suppliers/{id} — Update
  - DELETE /api/v1/suppliers/{id} — Soft delete
  - GET /api/v1/suppliers/{id}/products — Products from this supplier

Create all layers: models, schemas, repositories, services, routers.
Generate Alembic migration.

Business rules:
- Phone and email should be validated format
- Tax code is optional but must be unique if provided
- Cannot delete supplier if they have active purchase orders (future-proof this check)
```

---

## 4. Customer Management Module

```
Build the Customer Management module for MiniPOS following SYSTEM_PROMPT.md conventions.

Requirements:
- Customer model: id, name, phone (unique), email, address, customer_group (REGULAR/VIP/WHOLESALE), loyalty_points, total_spent, notes
- CustomerGroup: Use PostgreSQL ENUM

Endpoints:
  - GET /api/v1/customers — List with pagination, search, filter by group
  - GET /api/v1/customers/{id} — Detail with purchase history summary
  - POST /api/v1/customers — Create
  - PATCH /api/v1/customers/{id} — Update
  - DELETE /api/v1/customers/{id} — Soft delete
  - GET /api/v1/customers/{id}/receipts — Purchase history
  - PATCH /api/v1/customers/{id}/loyalty — Adjust loyalty points

Create all layers: models, schemas, repositories, services, routers.
Generate Alembic migration.

Business rules:
- Phone is required and must be unique
- Walk-in customers use a default "Guest" customer record
- Loyalty points: earn 1 point per 10,000 VND spent (configurable)
- VIP auto-upgrade: promote to VIP when total_spent > 5,000,000 VND
```

---

## 5. Inventory Management Module

```
Build the Inventory Management module for MiniPOS following SYSTEM_PROMPT.md conventions.

Requirements:
- Inventory model: id, product_id (unique), quantity, low_stock_threshold
- StockAdjustment model: id, product_id, adjustment_type (IN/OUT/ADJUSTMENT), quantity, reason, reference_id (receipt/purchase), created_by

Endpoints:
  - GET /api/v1/inventory — List all with current stock, low-stock flag
  - GET /api/v1/inventory/{product_id} — Stock detail for a product
  - GET /api/v1/inventory/low-stock — Products below threshold
  - POST /api/v1/inventory/adjust — Manual stock adjustment (admin)
  - GET /api/v1/inventory/{product_id}/history — Stock adjustment history
  - POST /api/v1/inventory/stock-take — Bulk stock reconciliation

Create all layers: models, schemas, repositories, services, routers.
Generate Alembic migration.

Business rules:
- Stock cannot go below 0 (raise error if OUT adjustment would cause negative)
- Every stock change must create a StockAdjustment record (audit trail)
- Low stock threshold default: 10 units (configurable per product)
- stock-take endpoint accepts array of {product_id, actual_quantity} and creates adjustments
- Auto-create inventory record when a new product is created (quantity: 0)
```

---

## 6. Payment & Receipt Module

```
Build the Payment and Receipt module for MiniPOS following SYSTEM_PROMPT.md conventions.

Requirements:
- Receipt model: id, receipt_number (unique, auto-generated), customer_id, total_amount, discount_amount, final_amount, payment_method (CASH/BANK_TRANSFER/E_WALLET), payment_status (PENDING/PAID/REFUNDED), notes, created_by
- ReceiptItem model: id, receipt_id, product_id, product_name (snapshot), quantity, unit_price, discount, subtotal
- PaymentTransaction model: id, receipt_id, amount, payment_method, transaction_ref, status, paid_at

Endpoints:
  - POST /api/v1/receipts — Create new receipt (sale transaction)
  - GET /api/v1/receipts — List with pagination, filter by date range, status, customer
  - GET /api/v1/receipts/{id} — Detail with items and payment info
  - POST /api/v1/receipts/{id}/pay — Process payment
  - POST /api/v1/receipts/{id}/refund — Process refund (full or partial)
  - GET /api/v1/receipts/daily-summary — Today's sales summary
  - GET /api/v1/receipts/export — Export receipts to CSV

Create all layers: models, schemas, repositories, services, routers.
Generate Alembic migration.

Business rules:
- Receipt number format: REC-YYYYMMDD-XXXX (auto-increment per day)
- Creating a receipt must:
  1. Validate all products exist and are active
  2. Check stock availability for all items
  3. Deduct stock (create StockAdjustment with type OUT)
  4. Update customer total_spent and loyalty_points
  5. All of the above in a single DB transaction (rollback if any fails)
- Refund must:
  1. Restore stock (StockAdjustment with type IN)
  2. Deduct customer total_spent and loyalty_points
  3. Create refund PaymentTransaction
- Product name/price stored as snapshot in ReceiptItem (don't reference live data)
- Daily summary: total sales, total receipts, average receipt value, payment method breakdown
```

---

## 7. Frontend — Feature Module Template

> Use this template for each frontend feature. Replace `{Module}` and `{module}` with actual names.

```
Build the {Module} management frontend feature for MiniPOS following SYSTEM_PROMPT.md conventions.

This feature corresponds to the backend {module} API endpoints.

Create these files in src/features/{module}/:

1. api/{module}-api.ts
   - Define TypeScript interfaces matching backend schemas
   - Create TanStack Query hooks: use{Module}s(), use{Module}(id), useCreate{Module}(), useUpdate{Module}(), useDelete{Module}()
   - All hooks should handle loading, error, and success states
   - Invalidate relevant queries on mutations

2. components/{Module}Table.tsx
   - Shadcn DataTable with columns matching the model
   - Sortable columns, search input, filter dropdowns
   - Pagination controls
   - Row actions: Edit, Delete (with confirmation dialog)
   - Empty state and loading skeleton

3. components/{Module}Form.tsx
   - Shadcn form using react-hook-form + zod validation
   - Used for both Create and Edit (detect via presence of initial data)
   - All fields with proper validation matching backend rules
   - Submit button with loading state

4. components/{Module}Detail.tsx
   - Detail view showing all fields
   - Related data (e.g., product's suppliers, customer's receipts)
   - Action buttons (Edit, Delete, custom actions)

5. pages/{Module}ListPage.tsx
   - Page layout: header with title + "Add New" button
   - Search bar + filters
   - {Module}Table component
   - Create/Edit modal or slide-over panel using {Module}Form

6. pages/{Module}DetailPage.tsx
   - Fetch single record by ID from URL params
   - Render {Module}Detail component

Make sure:
- All components are strictly typed (no "any")
- Loading and error states are handled everywhere
- Toast notifications on success/failure
- Responsive design (works on desktop and tablet)
- Use Shadcn components exclusively
```

---

## 8. Dashboard / Home Page

```
Build the Dashboard page for MiniPOS frontend following SYSTEM_PROMPT.md conventions.

Create src/features/dashboard/:

1. api/dashboard-api.ts
   - useDashboardStats() hook — fetches: today's revenue, total products, total customers, low-stock count
   - useRecentReceipts() hook — last 10 receipts
   - useSalesChart() hook — sales data for last 7/30 days

2. components/StatCard.tsx — Reusable card with icon, label, value, trend indicator
3. components/SalesChart.tsx — Line/bar chart using recharts showing daily sales
4. components/RecentReceiptsList.tsx — Table of recent receipts with status badges
5. components/LowStockAlert.tsx — Warning list of products below threshold
6. pages/DashboardPage.tsx — Layout combining all dashboard components

Design:
- 4 stat cards in a row at the top
- Sales chart (full width) below stats
- Two columns below: Recent Receipts (left), Low Stock Alerts (right)
- All data auto-refreshes every 60 seconds using TanStack Query refetchInterval
```

---

## Tips for Using These Prompts

1. **Always give the AI agent SYSTEM_PROMPT.md first** for project context
2. **Generate one module at a time** — don't try to do everything at once
3. **Follow this order**: Auth → Product → Supplier → Customer → Inventory → Payment/Receipt → Dashboard
4. **Review every generated file** — AI might miss edge cases
5. **Test after each module** — Use the TESTING.md prompts
6. **Commit after each working module** — Small, working commits