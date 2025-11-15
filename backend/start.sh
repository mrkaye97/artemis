# !/bin/bash

set -eo pipefail

alembic upgrade head
fastapi run --host 0.0.0 --port 8000 artemis/main.py
