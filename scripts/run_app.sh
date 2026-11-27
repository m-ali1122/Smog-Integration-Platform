#!/usr/bin/env bash
# Build the frontend if needed, then serve API + frontend on :8810.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -d app/frontend/dist ] && [ -f app/frontend/package.json ]; then
  (cd app/frontend && { [ -f package-lock.json ] && npm ci || npm install; } && npm run build)
fi
exec .venv/bin/python -m uvicorn app.backend.main:app --host 0.0.0.0 --port 8810
