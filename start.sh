#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Starting RepoAtlas Backend on http://127.0.0.1:8000 ..."
(cd "$ROOT_DIR/backend" && .venv/bin/uvicorn app.main:app --port 8000) &
BACK_PID=$!

echo "Starting RepoAtlas Frontend on http://127.0.0.1:3000 ..."
(cd "$ROOT_DIR/frontend" && npm run dev) &
FRONT_PID=$!

trap 'kill $BACK_PID $FRONT_PID 2>/dev/null || true' EXIT INT TERM
wait
