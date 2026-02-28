# MiniPOS - Frontend Development Progress

> Last updated: 2026-02-28
> Purpose: Track frontend build state across sessions.

---

## Project Overview

Current frontend stack:

| Layer | Technology |
|---|---|
| App | React 19 + TypeScript + Vite |
| Styling | Tailwind CSS + CSS variables |
| Data | TanStack Query + Axios |
| UI state | Zustand |
| Charts | Recharts |
| Forms | react-hook-form + zod (installed, not fully used yet) |
| Icons | Lucide React |
| Fonts | DM Sans + JetBrains Mono |

---

## Completed Scope

### 1) Frontend scaffold
- Created `frontend/` app with strict TS and alias setup (`@/*`).
- Configured Tailwind, PostCSS, ESLint, and Vite path aliases.
- Added app providers with QueryClient setup.

### 2) Design system implementation
- Implemented Horizon-inspired token system using project colors (green/gold/navy).
- Added global tokens in `frontend/src/index.css` (colors, shadows, radius, typography).
- Added reusable primitives:
  - `frontend/src/components/ui/button.tsx`
  - `frontend/src/components/ui/card.tsx`
  - `frontend/src/components/ui/badge.tsx`
  - `frontend/src/components/ui/skeleton.tsx`

### 3) Admin shell and routing
- App routing and lazy-loaded dashboard route in:
  - `frontend/src/routes/index.tsx`
- Not found page:
  - `frontend/src/routes/NotFoundPage.tsx`
- Admin shell:
  - `frontend/src/layouts/AdminLayout.tsx`
- Mobile sidebar behavior implemented.

### 4) Dashboard (admin-first)
- Implemented dashboard page and feature module:
  - `frontend/src/features/dashboard/pages/AdminDashboardPage.tsx`
  - `frontend/src/features/dashboard/api/dashboard-api.ts` (mock data)
  - `frontend/src/features/dashboard/types.ts`
- Implemented widgets:
  - KPI stats, revenue chart, payment mix chart
  - recent orders table (search/sort/pagination)
  - top selling products panel
  - low stock panel
  - quick actions

### 5) UX polish and layout fixes
- Fixed right overflow issues in content area and cards.
- Aligned header and content widths consistently.
- Restyled top header to Figma/Horizon-like composition while preserving current color identity.

### 6) CRUD entity pages implemented (frontend)
- Implemented CRUD pages and API hooks for:
  - Categories
  - Products
  - Suppliers
  - Customers
- Added shared form controls:
  - `frontend/src/components/ui/input.tsx`
  - `frontend/src/components/ui/select.tsx`
  - `frontend/src/components/ui/textarea.tsx`
- Added robust API error parsing helper:
  - `frontend/src/lib/utils.ts` -> `getApiErrorMessage(...)`

### 7) Reusable modal CRUD pattern
- Added reusable modal component:
  - `frontend/src/components/ui/crud-form-dialog.tsx`
- Added reusable modal state hook:
  - `frontend/src/hooks/useCrudModal.ts`
- Converted all entity create/edit flows from inline cards to modal-based forms.
- Confirmed modal can close from:
  - Top-right close button (`X`)
  - Backdrop click
  - Cancel button
  - `Esc` key

### 8) Dashboard quick action integration
- Wired dashboard "Add Product" quick action to open Product create flow:
  - Route: `/products?create=1`
  - Product page auto-opens create modal and clears query param.

### 9) Shared feedback UX (toast + confirm)
- Implemented global toast system:
  - `frontend/src/stores/toast-store.ts`
  - `frontend/src/hooks/useToast.ts`
  - `frontend/src/components/ui/toast-viewport.tsx`
- Implemented global confirm dialog system:
  - `frontend/src/stores/confirm-store.ts`
  - `frontend/src/hooks/useConfirmDialog.ts`
  - `frontend/src/components/ui/confirm-dialog-host.tsx`
- Mounted both in app providers.
- Replaced `window.confirm` usages in CRUD pages with shared confirm dialog.
- Added success toast notifications for create/update/delete flows.

### 10) Auth flow and route guards
- Added auth API and type layer:
  - `frontend/src/features/auth/api/auth-api.ts`
  - `frontend/src/features/auth/types.ts`
- Added auth store with session persistence:
  - `frontend/src/stores/auth-store.ts`
- Added app bootstrap session check (`/auth/me`) on startup:
  - `frontend/src/app/AuthBootstrap.tsx`
- Added login page and validation:
  - `frontend/src/features/auth/pages/LoginPage.tsx`
  - `frontend/src/features/auth/validators.ts`
- Added protected route wrapper:
  - `frontend/src/routes/RequireAuth.tsx`
- Updated router for `/login` and protected admin routes.
- Added logout action in admin header (calls `/auth/logout`, clears session, redirects to login).

### 11) Product variant builder UI (FE-only draft mode)
- Added dynamic variant builder in Product modal:
  - add/remove variants
  - add/remove typed attributes (`type_code` + `value`)
  - validate variant SKU uniqueness (within form)
  - validate type code format and attribute consistency
- Current integration mode:
  - Base product still submits to existing `/products` API
  - Variant payload is built and saved as draft in local storage key:
    - `product_variants_draft_payload`
  - FE shows info toast that variant draft was saved for BE integration.

### 12) Testing baseline (Vitest + RTL)
- Added test tooling and config:
  - `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`
  - `frontend/vite.config.ts` test config (`jsdom`, setup file, globals)
  - `frontend/src/test/setup.ts`
- Added scripts:
  - `npm run test`
  - `npm run test:run`
- Added initial tests:
  - `frontend/src/lib/utils.test.ts`
  - `frontend/src/features/auth/validators.test.ts`
- Current result:
  - 2 test files, 5 passing tests.

### 13) Product variant payload aligned to BE
- Updated FE variant builder to include required `name` field per BE `VariantCreate`.
- Variant draft payload now includes:
  - `name`, `sku`, `barcode`, `unit`, `cost_price`, `selling_price`, `is_active`, `attributes`
- Validation updated:
  - variant `name` is required.

### 14) Agricultural warehouse variant-type research (for BE seeding)
- Research basis: GS1 traceability/barcode identifiers, FAO fertilizer specifications, USDA grading standards.
- Recommended baseline `variant_types` for agricultural warehouse products:
  1. `GRADE` (select)
     - Example values: `USDA_NO_1`, `USDA_NO_2`, `PREMIUM`, `STANDARD`
  2. `SIZE_CLASS` (select)
     - Example values: `SMALL`, `MEDIUM`, `LARGE`, `EXTRA_LARGE`
  3. `PACK_SIZE` (text/select)
     - Example values: `1KG`, `5KG`, `25KG`, `50KG`, `1L`, `5L`
  4. `UOM` (select)
     - Example values: `PCS`, `KG`, `BOX`, `LITER`, `PACK`, `DOZEN`, `SET`
  5. `ORIGIN` (text/select)
     - Example values: ISO country code or region (`VN`, `TH`, `LOCAL`)
  6. `LOT_BATCH` (text)
     - Example values: supplier/manufacturer lot number (GS1 AI 10 compatibility)
  7. `SHELF_LIFE_CLASS` (select)
     - Example values: `SHORT`, `MEDIUM`, `LONG`
  8. `NPK_GRADE` (text/select) — for fertilizers
     - Example values: `15-15-15`, `17-17-17`, `19-19-19`
  9. `SEED_VARIETY` (text/select) — for seed products
  10. `GERMINATION_CLASS` (number/select) — for seed quality ranges

- Suggested rollout:
  - Start with: `GRADE`, `SIZE_CLASS`, `PACK_SIZE`, `ORIGIN`, `LOT_BATCH`, `NPK_GRADE`
  - Add domain-specific types (`SEED_VARIETY`, `GERMINATION_CLASS`) only for seed category.

---

## Validation Status

Checks run and passing:
- `cd frontend && npm run lint`
- `cd frontend && npm run build`

---

## Current Limitations / Pending

1. Dashboard data is mocked (`dashboard-api.ts`), not wired to backend yet.
2. Product variants are FE draft-only until BE variant endpoints are available.
3. Test coverage is still minimal (baseline exists; more component/integration tests needed).
4. Inventory / POS / Receipt feature pages are still pending.
5. Auth refresh-token auto-rotation interceptor is not implemented yet.

---

## Required BE API: Typed Product Variants (For FE Integration)

This section is the requested backend contract for flexible variant-by-type support.

### FE Goal
- Support product hierarchy:
  - Product (base info)
  - Category
  - Unit
  - Variants (multiple per product)
- Variant types must be dynamic by "type code" (not hardcoded to only size/color).

### Required Core Resources
1. `variant_types`
- Purpose: define variant dimension (example: `SIZE`, `COLOR`, `GRADE`, `PACK`, `WEIGHT`).
- Fields:
  - `id` (uuid)
  - `code` (unique string, uppercase)
  - `name`
  - `input_type` (`select` | `text` | `number`)
  - `is_active`
  - `sort_order`

2. `variant_type_values`
- Purpose: predefined values for select-style variant types.
- Fields:
  - `id` (uuid)
  - `variant_type_id`
  - `code` (optional)
  - `label`
  - `value` (string)
  - `sort_order`
  - `is_active`

3. `product_variants`
- Purpose: actual sellable SKUs under one product.
- Fields:
  - `id` (uuid)
  - `product_id`
  - `sku` (unique)
  - `barcode` (nullable unique)
  - `unit` or `unit_id` (recommend `unit_id` if unit master table exists)
  - `cost_price`
  - `selling_price`
  - `image_url` (nullable)
  - `is_active`
  - `attributes` (JSON map keyed by `variant_type.code`, e.g. `{ "SIZE": "L", "COLOR": "RED" }`)

### Required API Endpoints (minimum)
1. Variant Type Management
- `GET /variant-types`
- `POST /variant-types`
- `PATCH /variant-types/{id}`
- `DELETE /variant-types/{id}` (soft-delete preferred)

2. Variant Type Values
- `GET /variant-types/{id}/values`
- `POST /variant-types/{id}/values`
- `PATCH /variant-types/{id}/values/{value_id}`
- `DELETE /variant-types/{id}/values/{value_id}`

3. Product Variants
- `GET /products/{product_id}/variants`
- `POST /products/{product_id}/variants`
- `PATCH /products/{product_id}/variants/{variant_id}`
- `DELETE /products/{product_id}/variants/{variant_id}`

4. Product Detail Expansion
- `GET /products/{id}` should optionally include:
  - `variants[]`
  - `variant_schema` (active types + allowed values)
  - this can be via query flag: `?include=variants,variant_schema`

### FE Validation Rules Required from BE
- Unique SKU globally.
- Optional: unique barcode globally.
- `selling_price >= 0`, `cost_price >= 0`.
- Variant `attributes` keys must be valid active `variant_types.code`.
- If `input_type=select`, value must exist in `variant_type_values`.
- Return structured validation error details for FE inline rendering.

### FE Payload Shape (recommended)
- For create/update variant:
```json
{
  "sku": "PRD-APPLE-RED-L",
  "barcode": "8938505972042",
  "unit": "PCS",
  "cost_price": 12000,
  "selling_price": 15000,
  "is_active": true,
  "attributes": {
    "COLOR": "RED",
    "SIZE": "L"
  }
}
```

### FE Status
- FE modal architecture is ready to consume this contract.
- Dynamic variant builder is implemented in draft mode.
- Next FE step after BE endpoints are available:
  - Replace local draft save with real variant API calls
  - Render fields from `variant_schema`
  - Submit/create/update/delete `product_variants` in product flow.

---

## Next Frontend Task Suggestions

Recommended order for next session:

1. API integration layer:
   - Replace dashboard mock hooks with real endpoints once BE modules are ready.
2. Product variant API wiring:
   - Connect Product Variant Builder to real BE variant endpoints.
   - Remove local draft save fallback after BE is ready.
4. Test expansion:
   - Add coverage for auth, CRUD flows, and dashboard components.

---

## Quick Resume

```bash
cd frontend
npm install
npm run dev
```

Quality checks:

```bash
npm run lint
npm run build
```
