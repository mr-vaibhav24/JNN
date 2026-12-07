#!/usr/bin/env bash
# Every Docker command on the live server goes through here, so the same files are always used.
#   scripts/live.sh up -d --build --wait      start or update
#   scripts/live.sh ps                         what is running
#   scripts/live.sh logs --tail 50 api         the last lines of one part
# Neha's speech part is added by itself when JNN_SPEECH_URL is set in .env (docs/LIVE.md).
set -eu
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "No .env here. Make it first: node scripts/make-env.mjs (docs/LIVE.md, step 3)." >&2; exit 1; }
setting() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | tr -d "'\""; }
profiles=()
[ -n "$(setting JNN_SPEECH_URL)" ] && profiles=(--profile speech)
exec docker compose --env-file .env -f infra/docker-compose.yml -f infra/docker-compose.live.yml "${profiles[@]}" "$@"
