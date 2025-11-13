# Backend

## Introduction

The backend of this app is a Python / [FastAPI](https://fastapi.tiangolo.com) REST service. The database is Postgres 14, we use OpenSearch for searching for job postings for users, and Hatchet for a task queue.

## Tests

The project is tested with `pytest` and are backed by [`testcontainers`](https://testcontainers.com/) for Postgres and OpenSearch. Tests live in the `tests` directory and are split up into unit tests and integration tests.

- `zcli test`

## Linting

Running `zcli lint` will run `black`, `isort`, `ruff`, and `mypy` all with the same configuration as they run in CI.
