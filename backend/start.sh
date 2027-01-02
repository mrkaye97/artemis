# !/bin/bash

set -eo pipefail

alembic upgrade head
exec fastapi run --host 0.0.0 --port 8000 artemis/main.py
