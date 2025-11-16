.PHONY: help install fmt check lint test clean openapi-generate openapi-check frontend-fmt frontend-check frontend-lint run run-no-rebuild migration migrate rollback psql deploy deploy-be deploy-fe

help:
	@echo "Available targets:"
	@echo "  install             - Install backend dependencies using poetry"
	@echo "  fmt                 - Format backend code with black and isort"
	@echo "  check               - Run type checking (mypy) and linting (ruff)"
	@echo "  lint                - Run fmt and check"
	@echo "  test                - Run tests with pytest"
	@echo "  clean               - Remove Python cache files and directories"
	@echo ""
	@echo "Docker targets:"
	@echo "  run                 - Build and run docker containers (db, artemis, web, db-migrate, worker)"
	@echo "  run-no-rebuild      - Run docker containers without rebuilding"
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
	cd backend && poetry run ruff check .

lint: fmt check

test:
	cd backend && poetry run python3 -m pytest --disable-warnings --log-disable=zen --log-cli-level=ERROR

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
	cd frontend && pnpm run lint

frontend-lint: frontend-fmt frontend-check

# Docker targets
run:
	docker compose up -d && cd backend && poetry run fastapi dev --host=0.0.0.0 --port=8000 artemis/main.py

run-fe:
	cd frontend && pnpm dev --port 3000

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
