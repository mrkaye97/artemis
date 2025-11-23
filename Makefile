.PHONY: help setup install fmt check lint test clean openapi-generate openapi-check frontend-fmt frontend-check frontend-lint run run-fe run-be stop migration migrate rollback psql deploy deploy-be deploy-fe

help:
	@echo "Available targets:"
	@echo "  setup               - Install all prerequisites and dependencies (poetry, pnpm, packages)"
	@echo "  install             - Install backend dependencies using poetry"
	@echo "  fmt                 - Format backend code with black and isort"
	@echo "  check               - Run type checking (mypy) and linting (ruff)"
	@echo "  lint                - Run fmt and check"
	@echo "  test                - Run tests with pytest"
	@echo "  clean               - Remove Python cache files and directories"
	@echo ""
	@echo "Docker targets:"
	@echo "  run                 - Start all services (backend, frontend, docker) - Ctrl+C to stop"
	@echo "  run-fe              - Start only the frontend"
	@echo "  run-be              - Start only the backend (with docker services)"
	@echo "  stop                - Stop all docker services"
	@echo ""
	@echo "Migration targets:"
	@echo "  migration           - Create a new migration (usage: make migration msg='description' [auto=true])"
	@echo "  migrate             - Run migrations to head or specific version (usage: make migrate [id=version])"
	@echo "  rollback            - Rollback migrations (usage: make rollback [id=version|count=N])"
	@echo ""
	@echo "OpenAPI targets:"
	@echo "  openapi-generate    - Generate TypeScript schema from OpenAPI spec"
	@echo "  openapi-check       - Check if OpenAPI spec and TypeScript schema are in sync"
	@echo ""
	@echo "Frontend targets:"
	@echo "  frontend-fmt        - Format frontend code with prettier"
	@echo "  frontend-check      - Run frontend linting (eslint)"
	@echo "  frontend-lint       - Run frontend formatting and linting"

setup:
	@echo "==> Setting up Artemis development environment..."
	@echo ""
	@echo "==> Checking for Node.js..."
	@if ! command -v node > /dev/null 2>&1; then \
		echo "❌ Node.js is not installed. Please install Node.js >= 20.0.0 from https://nodejs.org/"; \
		exit 1; \
	fi
	@echo "✓ Node.js $$(node --version) found"
	@echo ""
	@echo "==> Checking for Poetry..."
	@if ! command -v poetry > /dev/null 2>&1; then \
		echo "Poetry not found. Installing Poetry..."; \
		curl -sSL https://install.python-poetry.org | python3 -; \
		echo "✓ Poetry installed. You may need to add it to your PATH."; \
		echo "  Run: export PATH=\"\$$HOME/.local/bin:\$$PATH\""; \
	else \
		echo "✓ Poetry $$(poetry --version) found"; \
	fi
	@echo ""
	@echo "==> Checking for pnpm..."
	@if ! command -v pnpm > /dev/null 2>&1; then \
		echo "pnpm not found. Installing pnpm..."; \
		npm install -g pnpm; \
		echo "✓ pnpm installed"; \
	else \
		echo "✓ pnpm $$(pnpm --version) found"; \
	fi
	@echo ""
	@echo "==> Installing backend dependencies..."
	cd backend && poetry install --all-extras --no-root
	@echo "✓ Backend dependencies installed"
	@echo ""
	@echo "==> Installing frontend dependencies..."
	cd frontend && pnpm install
	@echo "✓ Frontend dependencies installed"
	@echo ""
	@if [ ! -f backend/.env ]; then \
		echo "==> Creating .env template..."; \
		echo "DATABASE_URL=postgresql://postgres:postgres@localhost:5442/artemis" > backend/.env; \
		echo "S3_ENDPOINT=http://localhost:9000" >> backend/.env; \
		echo "S3_ACCESS_KEY=user" >> backend/.env; \
		echo "S3_SECRET_KEY=password" >> backend/.env; \
		echo "S3_BUCKET=artemis" >> backend/.env; \
		echo "OPENAI_API_KEY=your_openai_api_key_here" >> backend/.env; \
		echo "✓ Created backend/.env template"; \
		echo "⚠️  Don't forget to update OPENAI_API_KEY in backend/.env"; \
	else \
		echo "✓ backend/.env already exists"; \
	fi
	@echo ""
	@echo "==> Setup complete! Next steps:"
	@echo "  1. Update backend/.env with your OpenAI API key"
	@echo "  2. Start services: make run"
	@echo "  3. Visit http://localhost:3000"

install:
	cd backend && poetry install

fmt:
	@echo "Running black..."
	cd backend && poetry run black .
	@echo "Running isort..."
	cd backend && poetry run isort .

check:
	@echo "Running mypy..."
	cd backend && poetry run mypy . --strict
	@echo "Running ruff..."
	cd backend && poetry run ruff . --fix

lint-backend: fmt check

lint: lint-backend frontend-lint

test:
	ENV=TEST cd backend && poetry run python3 -m pytest --disable-warnings --log-disable=artemis --log-cli-level=ERROR -s -vv $(if $(k),-k $(k),)

clean:
	find backend -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find backend -type f -name "*.pyc" -delete
	find backend -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find backend -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find backend -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true

# OpenAPI targets
openapi-generate:
	@echo "Generating OpenAPI spec from backend..."
	cd backend && poetry run python -c "from artemis.main import app; import json; print(json.dumps(app.openapi()))" > ../openapi.json
	@echo "Generating TypeScript schema from OpenAPI spec..."
	npx --yes openapi-typescript@6.7.5 openapi.json -o frontend/src/types/schema.d.ts
	rm openapi.json
	@echo "Successfully generated TypeScript schema at frontend/src/types/schema.d.ts"

openapi-check:
	@echo "Generating OpenAPI spec from backend..."
	cd backend && poetry run python -c "from artemis.main import app; import json; print(json.dumps(app.openapi()))" > ../openapi-tmp.json
	@echo "Generating TypeScript schema to compare..."
	npx --yes openapi-typescript@6.7.5 openapi-tmp.json -o openapi-tmp.d.ts
	@echo "Comparing schemas..."
	@if diff -q frontend/src/types/schema.d.ts openapi-tmp.d.ts > /dev/null 2>&1; then \
		echo "✓ OpenAPI spec and TypeScript schema are in sync"; \
		rm -f openapi-tmp.json openapi-tmp.d.ts; \
	else \
		echo "✗ Schemas do not match. Please run 'make openapi-generate' to update."; \
		rm -f openapi-tmp.json openapi-tmp.d.ts; \
		exit 1; \
	fi

# Frontend targets
frontend-fmt:
	cd frontend && npx --yes prettier . --write

frontend-check:
	cd frontend && pnpm run lint && pnpm exec tsc

frontend-lint: frontend-fmt frontend-check

run:
	@echo "Starting Artemis..."
	@echo ""
	@trap 'echo ""; echo "Shutting down..."; pkill -TERM -P $$$$; sleep 2; pkill -9 -P $$$$ 2>/dev/null || true; echo "✓ Services stopped"; exit 0' INT TERM; \
	docker compose up -d && \
	echo "✓ Docker services started" && \
	echo "" && \
	echo "Starting backend and frontend..." && \
	echo "Backend: http://localhost:8000" && \
	echo "Frontend: http://localhost:3000" && \
	echo "" && \
	echo "Press Ctrl+C to shut down" && \
	echo "" && \
	(cd backend && poetry run pgq --pg-dsn=postgresql://postgres:postgres@localhost:5442/artemis verify --expect present || poetry run pgq --pg-dsn=postgresql://postgres:postgres@localhost:5442/artemis install && poetry run fastapi dev --host=0.0.0.0 --port=8000 artemis/main.py) & \
	(cd frontend && pnpm dev --port 3000) & \
	wait

run-fe:
	cd frontend && pnpm dev --port 3000

run-be:
	docker compose up -d && cd backend && poetry run fastapi dev --host=0.0.0.0 --port=8000 artemis/main.py

stop:
	@echo "Stopping all services..."
	docker compose stop
	@echo "✓ All services stopped"

# Migration targets
migration:
ifndef msg
	@echo "Error: msg parameter is required"
	@echo "Usage: make migration msg='your migration description' [auto=true]"
	@exit 1
endif
ifdef auto
	cd backend && (export DATABASE_URL=postgresql://postgres:postgres@localhost:5442/artemis && poetry run alembic revision --autogenerate -m '$(msg)'; unset DATABASE_URL)
else
	cd backend && (export DATABASE_URL=postgresql://postgres:postgres@localhost:5442/artemis && poetry run alembic revision -m '$(msg)'; unset DATABASE_URL)
endif

migrate:
	cd backend && (export DATABASE_URL=postgresql://postgres:postgres@localhost:5442/artemis && poetry run alembic upgrade $(if $(id),$(id),head); unset DATABASE_URL)

rollback:
ifeq ($(id)$(count),)
	@echo "Error: You must specify either 'id' or 'count'"
	@echo "Usage: make rollback id=version_id"
	@echo "   or: make rollback count=N"
	@exit 1
endif
ifneq ($(id),)
ifneq ($(count),)
	@echo "Error: You must specify only one of 'id' or 'count'"
	@exit 1
endif
endif
ifdef count
	cd backend && (export DATABASE_URL=postgresql://postgres:postgres@localhost:5442/artemis && poetry run alembic downgrade -$(count); unset DATABASE_URL)
else
	cd backend && (export DATABASE_URL=postgresql://postgres:postgres@localhost:5442/artemis && poetry run alembic downgrade $(id); unset DATABASE_URL)
endif

psql:
	psql postgresql://postgres:postgres@localhost:5442/artemis

deploy-be:
	cd backend && docker buildx build \
		--platform linux/amd64,linux/arm64 \
		-t mrkaye97/artemis-backend:latest \
		--push \
		.

deploy-fe:
	cd frontend && docker buildx build \
		--platform linux/amd64,linux/arm64 \
		-t mrkaye97/artemis-frontend:latest \
		--push \
		.

deploy: deploy-be deploy-fe
	@echo "Deployed backend and frontend images to Docker Hub"
