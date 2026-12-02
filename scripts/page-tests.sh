#!/usr/bin/env bash
# Starts the real server, job worker and website, runs the page tests, and always stops everything.
# Needs: services running, .env loaded, database ready, website built. Run from the project folder.
set -u
pids=()
trap 'kill "${pids[@]}" 2>/dev/null; wait' EXIT
cd apps/api
PYTHONUNBUFFERED=1 .venv/bin/python -m uvicorn app.main:app --port 8000 > server.txt 2>&1 & pids+=($!)
.venv/bin/python -m procrastinate --app=app.jobs.app worker > worker.txt 2>&1 & pids+=($!)
cd ../voice-ai
.venv/bin/python -m uvicorn agent.main:app --port 8001 > voice.txt 2>&1 & pids+=($!)
cd ../web
node_modules/.bin/next start -H localhost -p 3000 > web.txt 2>&1 & pids+=($!)
for address in http://127.0.0.1:8000/ready http://127.0.0.1:8001/health http://localhost:3000/login; do
  for _ in $(seq 60); do curl -sf -o /dev/null "$address" && continue 2; sleep 1; done
  echo "::error::not ready: $address"; tail -30 ../api/server.txt web.txt; exit 1
done
code=0
pnpm exec playwright test || code=$?
(cd ../voice-ai && .venv/bin/python ../../scripts/neha_load.py 50) || code=$?
# The load test comes last, because it fills ward 72 with complaints.
(cd ../api && .venv/bin/python ../../scripts/load_test.py 500) || code=$?
if [ "$code" -ne 0 ]; then
  # The log holds only made-up test numbers.
  for f in ../api/server.txt ../api/worker.txt ../voice-ai/voice.txt web.txt; do echo "== $f"; tail -25 "$f"; done
fi
exit "$code"
