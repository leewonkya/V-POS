.PHONY: help up down restart logs ps shell-be migrate migrate-create seed test-be lint-be

# ─── Help ─────────────────────────────────────────────────────────────────────
help:
	@echo "MiniPOS — Available commands:"
	@echo ""
	@echo "  Docker:"
	@echo "    make up            Start all services (detached)"
	@echo "    make down          Stop all services"
	@echo "    make restart       Restart all services"
	@echo "    make logs          Tail logs (all services)"
	@echo "    make logs-be       Tail backend logs"
	@echo "    make ps            Show running containers"
	@echo ""
	@echo "  Backend:"
	@echo "    make shell-be      Open shell in backend container"
	@echo "    make migrate       Run Alembic migrations"
	@echo "    make migrate-create MSG='description'  Create new migration"
	@echo "    make seed          Run seed data (admin user)"
	@echo "    make test-be       Run backend tests"
	@echo "    make lint-be       Run ruff linter"
	@echo ""
	@echo "  Dev:"
	@echo "    make dev-be        Run backend locally (without Docker)"

# ─── Docker ───────────────────────────────────────────────────────────────────
up:
	docker compose up -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

logs-be:
	docker compose logs -f backend

ps:
	docker compose ps

# ─── Backend ──────────────────────────────────────────────────────────────────
shell-be:
	docker compose exec backend bash

migrate:
	docker compose exec backend alembic upgrade head

migrate-create:
	docker compose exec backend alembic revision --autogenerate -m "$(MSG)"

migrate-down:
	docker compose exec backend alembic downgrade -1

seed:
	docker compose exec backend python seeds/seed_admin.py

test-be:
	docker compose exec backend pytest tests/ -v

test-be-unit:
	docker compose exec backend pytest tests/unit/ -v

test-be-integration:
	docker compose exec backend pytest tests/integration/ -v

test-be-coverage:
	docker compose exec backend pytest tests/ --cov=app --cov-report=html

lint-be:
	docker compose exec backend ruff check app/ --fix

# ─── Local dev (without Docker) ───────────────────────────────────────────────
dev-be:
	cd backend && poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-migrate:
	cd backend && poetry run alembic upgrade head

dev-seed:
	cd backend && poetry run python seeds/seed_admin.py
