.PHONY: install dev dev-web dev-api dev-agent check lint test typecheck

install:
	cd apps/web && pnpm install --frozen-lockfile
	cd services/api && uv sync
	cd services/agent && uv sync

# Runs web (3000) and API (8000). Agent needs LiveKit keys: run `make dev-agent` separately.
dev:
	$(MAKE) -j2 dev-web dev-api

dev-web:
	cd apps/web && pnpm dev

dev-api:
	cd services/api && uv run uvicorn app.main:app --reload --port 8000

dev-agent:
	cd services/agent && uv run python -m agent.main dev

lint:
	cd services/api && uv run ruff check . && uv run ruff format --check .
	cd services/agent && uv run ruff check . && uv run ruff format --check .
	cd apps/web && pnpm lint

typecheck:
	cd apps/web && pnpm typecheck

test:
	cd services/api && uv run pytest -q
	cd services/agent && uv run pytest -q

check: lint typecheck test
