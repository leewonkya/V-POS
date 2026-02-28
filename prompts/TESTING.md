# Testing Prompts — MiniPOS

> Use these prompts to generate tests for your POS system. Always load `SYSTEM_PROMPT.md` as context first.

---

## How to Use

1. Load `SYSTEM_PROMPT.md` as context
2. Also load the actual source code of the module you want to test
3. Copy the relevant testing prompt
4. Review generated tests and adjust assertions as needed

---

## Testing Strategy Overview

```
Layer          | Tool         | What to Test
---------------|-------------|------------------------------------------
Backend Unit   | pytest      | Services, utils, validators (mock DB)
Backend Integ  | pytest+httpx| Full API request → response (real test DB)
Frontend Unit  | vitest      | Hooks, utils, store logic
Frontend Integ | vitest+RTL  | Component rendering, user interactions
Mobile         | flutter_test| Widget tests, provider tests
E2E (future)   | Playwright  | Full user flows through the browser
```

---

## 0. Test Infrastructure Setup

### 0.1 — Backend Test Setup

```
Set up the testing infrastructure for MiniPOS backend following SYSTEM_PROMPT.md conventions.

Create:

1. tests/conftest.py with these fixtures:
   - test_engine — Create async SQLAlchemy engine pointing to test database
   - test_session — Async session with transaction rollback after each test
   - test_client — httpx.AsyncClient with FastAPI TestClient, using test_session
   - test_user — Create and return a test user (ADMIN role)
   - auth_headers — Return {"Authorization": "Bearer {token}"} for test_user
   - Override get_db dependency to use test_session

2. tests/factories.py:
   - UserFactory — Generate fake users with faker
   - ProductFactory — Generate fake products with random prices, SKUs
   - CategoryFactory, SupplierFactory, CustomerFactory
   - ReceiptFactory, ReceiptItemFactory
   - All factories should accept overrides via kwargs
   - Use factory pattern (not factory_boy — keep it simple with functions)

3. tests/utils.py:
   - Helper functions: create_test_product(), create_test_receipt(), etc.
   - These call factories + insert into test DB

4. pytest.ini or pyproject.toml [tool.pytest.ini_options]:
   - asyncio_mode = "auto"
   - Set test database URL
   - Filter warnings

5. Add test dependencies to pyproject.toml:
   - pytest, pytest-asyncio, httpx, faker, pytest-cov

Make sure:
- Each test runs in isolation (transaction rollback)
- Test DB is created/dropped automatically
- Tests can run with: `pytest tests/ -v`
```

### 0.2 — Frontend Test Setup

```
Set up the testing infrastructure for MiniPOS frontend following SYSTEM_PROMPT.md conventions.

Create:

1. vitest.config.ts — Configure vitest with jsdom environment, path aliases
2. src/test/setup.ts — Global setup (cleanup after each test)
3. src/test/test-utils.tsx:
   - Custom render function that wraps components with:
     - QueryClientProvider (with test QueryClient)
     - BrowserRouter (for routing)
   - createTestQueryClient() — QueryClient with retry: false, cacheTime: 0
   - mockApi() — Helper to mock axios responses

4. src/test/mocks/handlers.ts:
   - MSW (Mock Service Worker) handlers for common API endpoints
   - Or simple axios mock setup if you prefer

5. Add test dependencies:
   - vitest, @testing-library/react, @testing-library/jest-dom
   - @testing-library/user-event, msw (optional)

Make sure:
- Tests run with: `pnpm test`
- Coverage report with: `pnpm test:coverage`
```

---

## 1. Backend Unit Tests

### Service Layer Tests

```
Write unit tests for the {MODULE_NAME}Service in MiniPOS.

Source file: app/services/{module}_service.py

Test file: tests/unit/test_{module}_service.py

Guidelines:
- Mock the repository layer (don't hit real DB)
- Test each service method independently
- Cover these scenarios for each method:

For CREATE operations:
- ✅ Successful creation with valid data
- ❌ Validation error (missing required fields)
- ❌ Duplicate unique field (e.g., SKU, phone, email)
- ❌ Invalid relationships (e.g., non-existent category_id)

For READ operations:
- ✅ Get by ID — found
- ❌ Get by ID — not found (raises NotFound)
- ✅ Get all — with pagination
- ✅ Get all — with search/filter
- ✅ Get all — empty result

For UPDATE operations:
- ✅ Successful update with valid data
- ❌ Update non-existent record
- ❌ Update with duplicate unique field
- ✅ Partial update (only some fields)

For DELETE operations:
- ✅ Successful soft delete
- ❌ Delete non-existent record
- ❌ Delete with dependencies (if applicable)

For business logic:
- Test all business rules defined in CODE_GENERATION.md for this module
- Test edge cases and boundary conditions

Use pytest.mark.asyncio for all async tests.
Use unittest.mock.AsyncMock for mocking async repository methods.
Use pytest.raises for expected exceptions.

Example structure:
```python
class TestProductService:
    @pytest.fixture
    def mock_repo(self):
        return AsyncMock(spec=ProductRepository)

    @pytest.fixture
    def service(self, mock_repo):
        return ProductService(repo=mock_repo)

    async def test_create_product_success(self, service, mock_repo):
        # Arrange
        mock_repo.create.return_value = ProductFactory()
        # Act
        result = await service.create(ProductCreateSchema(...))
        # Assert
        assert result.name == "..."
        mock_repo.create.assert_called_once()
```
```

### Repository Layer Tests

```
Write unit tests for the {MODULE_NAME}Repository in MiniPOS.

Source: app/repositories/{module}_repo.py
Test: tests/unit/test_{module}_repo.py

These tests use a real test database (not mocked) to verify SQL queries work correctly.

Use the test_session fixture from conftest.py.

Test:
- CRUD operations work correctly with actual SQL
- Pagination returns correct page/total
- Search/filter queries return expected results
- Soft delete sets is_deleted=True and doesn't return in normal queries
- Custom query methods return correct data

For each test:
1. Arrange — Insert test data using factories
2. Act — Call repository method
3. Assert — Verify returned data and DB state

Always clean up test data (handled by transaction rollback in conftest.py).
```

---

## 2. Backend Integration Tests

### API Endpoint Tests

```
Write integration tests for the {MODULE_NAME} API endpoints in MiniPOS.

Source: app/api/v1/{module}.py
Test: tests/integration/test_{module}_api.py

Use test_client and auth_headers fixtures from conftest.py.

For each endpoint, test:

GET list endpoint:
- ✅ Returns paginated list
- ✅ Search filter works
- ✅ Empty list returns empty array (not error)
- ❌ Unauthorized (no token) → 401

GET detail endpoint:
- ✅ Returns correct record
- ❌ Non-existent ID → 404
- ❌ Unauthorized → 401

POST create endpoint:
- ✅ Creates and returns new record with 201
- ❌ Invalid data → 422 (validation error)
- ❌ Duplicate unique field → 400/409
- ❌ Unauthorized → 401

PATCH update endpoint:
- ✅ Updates and returns modified record
- ❌ Non-existent ID → 404
- ❌ Invalid data → 422
- ❌ Unauthorized → 401

DELETE endpoint:
- ✅ Soft deletes, returns 204
- ❌ Non-existent ID → 404
- ❌ Unauthorized → 401
- ✅ Deleted record no longer appears in GET list

Cross-module tests (if applicable):
- Creating a receipt deducts inventory
- Deleting a category nullifies product.category_id
- Customer total_spent updates after receipt

Example structure:
```python
class TestProductAPI:
    endpoint = "/api/v1/products"

    async def test_create_product(self, test_client, auth_headers):
        payload = {"name": "Test Product", "sku": "TST-001", ...}
        response = await test_client.post(
            self.endpoint, json=payload, headers=auth_headers
        )
        assert response.status_code == 201
        data = response.json()["data"]
        assert data["name"] == "Test Product"
        assert data["id"] is not None

    async def test_create_product_unauthorized(self, test_client):
        response = await test_client.post(self.endpoint, json={})
        assert response.status_code == 401
```

Important:
- Test the full request → response cycle
- Verify response body matches expected schema
- Check DB state after write operations
- Test with both ADMIN and STAFF roles where applicable
```

---

## 3. Frontend Unit Tests

### API Hooks Tests

```
Write unit tests for the {MODULE_NAME} TanStack Query hooks in MiniPOS.

Source: src/features/{module}/api/{module}-api.ts
Test: src/features/{module}/__tests__/{module}-api.test.ts

Test each hook:
- use{Module}s() — Fetches list, handles loading/error states
- use{Module}(id) — Fetches single record
- useCreate{Module}() — Mutation creates record, invalidates list query
- useUpdate{Module}() — Mutation updates record, invalidates queries
- useDelete{Module}() — Mutation deletes record, invalidates list query

For each hook test:
1. Mock the API response (using MSW or axios mock)
2. Render hook using renderHook from @testing-library/react
3. Assert loading → success state transition
4. Assert returned data matches mock
5. For mutations: verify onSuccess invalidates correct queries

Use the custom test utils wrapper with QueryClientProvider.
```

### Component Tests

```
Write component tests for the {MODULE_NAME} feature in MiniPOS.

Test: src/features/{module}/__tests__/{Module}Table.test.tsx

For {Module}Table:
- ✅ Renders loading skeleton when data is loading
- ✅ Renders table rows when data is loaded
- ✅ Shows empty state when no data
- ✅ Search input filters results
- ✅ Pagination controls work
- ✅ Delete button shows confirmation dialog
- ✅ Click row navigates to detail

For {Module}Form:
- ✅ Renders all form fields
- ✅ Shows validation errors for required fields
- ✅ Submits form with correct data
- ✅ Pre-fills data in edit mode
- ✅ Disables submit button while submitting
- ❌ Invalid input shows field-level error

Use:
- @testing-library/react for rendering
- @testing-library/user-event for interactions
- screen.getByRole, screen.getByText for queries
- waitFor for async state changes
```

---

## 4. Flutter Mobile Tests

```
Write tests for the {MODULE_NAME} feature in MiniPOS Flutter app.

For the model:
- Test fromJson() correctly parses API response
- Test toJson() produces correct output
- Test model equality and copyWith

For the repository:
- Mock Dio HTTP client
- Test each API call method
- Test error handling (network error, 401, 404, 500)

For the provider/bloc:
- Test state transitions: loading → success
- Test state transitions: loading → error
- Test data refresh
- Test pagination

For widgets:
- Test list screen renders items
- Test empty state
- Test form validation
- Test form submission

Use:
- flutter_test package
- mockito for mocking
- WidgetTester for widget tests
```

---

## 5. Cross-Module / Business Logic Tests

```
Write integration tests for cross-module business logic in MiniPOS.

Test file: tests/integration/test_business_flows.py

These tests verify complete business workflows across multiple modules:

1. **Complete Sale Flow:**
   - Create a product with inventory
   - Create a customer
   - Create a receipt with 3 items
   - Process payment
   - Verify: inventory decreased, customer total_spent updated, loyalty points added
   - Verify: receipt status is PAID

2. **Refund Flow:**
   - Start from a completed sale (above)
   - Process full refund
   - Verify: inventory restored, customer total_spent decreased, loyalty points deducted
   - Verify: receipt status is REFUNDED, refund transaction created

3. **Low Stock Alert Flow:**
   - Create product with quantity 15, threshold 10
   - Create receipt that buys 8 units (remaining: 7)
   - Verify: product appears in low-stock list
   - Restock 20 units via stock adjustment
   - Verify: product no longer in low-stock list

4. **Customer VIP Upgrade Flow:**
   - Create customer with group REGULAR
   - Process multiple receipts totaling > 5,000,000 VND
   - Verify: customer auto-upgraded to VIP

5. **Product-Supplier Relationship:**
   - Create supplier, create product, link them
   - Verify: product detail shows supplier, supplier detail shows product
   - Delete supplier link
   - Verify: product still exists, just unlinked

Each test should:
- Set up all required data from scratch
- Execute the full workflow step by step
- Assert state at each important step (not just the end)
- Clean up via transaction rollback
```

---

## 6. Performance / Load Test Prompt (Future)

```
Write a basic performance test for MiniPOS using locust or pytest-benchmark.

Test:
1. GET /api/v1/products with 10,000 products in DB — should respond < 200ms
2. POST /api/v1/receipts with 20 items — should respond < 500ms
3. GET /api/v1/inventory/low-stock with 50,000 products — should respond < 300ms
4. Concurrent: 50 simultaneous receipt creations — no race conditions on inventory

This is for future reference. Don't implement until core features are stable.
```

---

## Test Running Commands

Add these to your Makefile:

```makefile
# Backend tests
test-be:
	cd backend && poetry run pytest tests/ -v

test-be-unit:
	cd backend && poetry run pytest tests/unit/ -v

test-be-integration:
	cd backend && poetry run pytest tests/integration/ -v

test-be-coverage:
	cd backend && poetry run pytest tests/ --cov=app --cov-report=html

# Frontend tests
test-fe:
	cd frontend && pnpm test

test-fe-watch:
	cd frontend && pnpm test:watch

test-fe-coverage:
	cd frontend && pnpm test:coverage

# Mobile tests
test-mobile:
	cd mobile && flutter test

# All tests
test-all: test-be test-fe test-mobile
```

---

## Tips

1. **Write tests alongside code** — Don't leave testing to the end
2. **Test behavior, not implementation** — Test what the code does, not how
3. **One assertion focus per test** — Each test should verify one thing
4. **Use descriptive test names** — `test_create_product_with_duplicate_sku_returns_400` > `test_create_error`
5. **Don't test the framework** — Don't test that FastAPI routing works; test YOUR logic
6. **Keep tests fast** — Unit tests < 1s each, integration tests < 5s each
7. **Run tests before every commit** — Add to pre-commit hook or CI