#!/usr/bin/env bash
# Starts the real server, runs e2e.py, and always stops the server. Run from apps/api.
# The server starts without "uv run", so it never blocks uv's cleanup.
set -u
.venv/bin/python -m uvicorn app.main:app --port 8000 > server.txt 2>&1 &
server=$!
code=0
.venv/bin/python ../../scripts/e2e.py || code=$?
kill "$server"; wait "$server" || true
if [ "$code" -ne 0 ]; then tail -30 server.txt; fi
exit "$code"
