#!/usr/bin/env bash
set -euo pipefail
alembic upgrade head
python -m app.seed --documents 40 --annotations 100 --only-if-empty
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
