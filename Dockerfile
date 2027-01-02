FROM --platform=$BUILDPLATFORM node:22-alpine AS frontend-builder

WORKDIR /app

RUN corepack enable

COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --prod --frozen-lockfile

COPY frontend/ .

ENV VITE_API_URL=""
RUN pnpm build

FROM python:3.12-slim-bookworm AS builder

RUN pip install poetry==1.6.1

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV POETRY_VERSION=1.5.0
ENV POETRY_CACHE_DIR=/tmp/poetry_cache
ENV POETRY_NO_INTERACTION=1
ENV POETRY_VIRTUALENVS_IN_PROJECT=1
ENV POETRY_VIRTUALENVS_CREATE=1

WORKDIR /opt/backend

COPY backend/pyproject.toml backend/poetry.lock ./

RUN apt-get update \
    && apt-get install -y wget gnupg2 curl \
    && rm -rf /var/lib/apt/lists/*

RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get install -y unzip jq \
    ca-certificates \
    libpq-dev \
    gcc

RUN --mount=type=cache,target=$POETRY_CACHE_DIR poetry install --no-root --without dev

FROM python:3.12-slim-bookworm AS runtime

ENV VIRTUAL_ENV=/opt/backend/.venv \
    PATH="/opt/backend/.venv/bin:$PATH" \
    PYTHONPATH=.

COPY --from=builder ${VIRTUAL_ENV} ${VIRTUAL_ENV}

## TODO: Figure out how to copy these from the builder
RUN apt-get update \
    && apt-get install -y wget gnupg2 curl \
    && rm -rf /var/lib/apt/lists/*

RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get install -y unzip jq \
    ca-certificates \
    libpq-dev \
    gcc


COPY backend/ /opt/backend
COPY --from=frontend-builder /app/dist /opt/backend/static

RUN python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"

WORKDIR /opt/backend
