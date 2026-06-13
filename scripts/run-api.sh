#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$ROOT"
exec uvicorn backend.api.main:app --host "${API_HOST:-0.0.0.0}" --port "${API_PORT:-8080}" --reload
