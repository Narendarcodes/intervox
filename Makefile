.PHONY: install dev dev-web dev-api dev-agent check lint test typecheck secrets gate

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
	cd apps/web && pnpm unit
	cd apps/web && pnpm e2e --reporter=line
	cd services/agent && uv run pytest -q --cov=agent --cov-report=
	# iv-5d: engine + metrics coverage floor, per file (AC-5d)
	cd services/agent && uv run coverage report --include=agent/engine.py --fail-under=95
	cd services/agent && uv run coverage report --include=agent/metrics_math.py --fail-under=95
	cd services/agent && uv run coverage report --include=agent/config.py --fail-under=95
	cd services/agent && uv run coverage report --include=agent/runner.py --fail-under=95
	cd services/agent && uv run coverage report --include=agent/planner.py --fail-under=95
	cd services/agent && uv run coverage report --include=agent/store.py --fail-under=95
	cd services/agent && uv run coverage report --include=agent/session_fx.py --fail-under=95
	cd services/agent && uv run coverage report --include=agent/metrics.py --fail-under=95

# Secret scan over git history (gitleaks 8.30.1, MIT).
secrets:
	gitleaks git --no-banner --redact .

check: lint typecheck test secrets

# make check + evidence file in .kernel/evidence/ (AC-ci.4)
gate:
	scripts/gate.sh
