#!/usr/bin/env bash
# Installs the newest version on the live server (docs/LIVE.md, "Updating").
# 1. a backup first, 2. the new code from GitHub, 3. start (new tables are made), 4. the checks.
# If a check fails, the old version's backup is in backups/; see "If an update goes wrong".
set -eu
cd "$(dirname "$0")/.."
setting() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | tr -d "'\""; }

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "Files of the project were changed on this server. Nothing was done:" >&2
  git status --short --untracked-files=no >&2
  exit 1
fi
if [ -n "$(setting JNN_BACKUP_PUBLIC_KEY)" ] && scripts/live.sh ps --status running -q postgres | grep -q .; then
  echo "== backup before the update"
  (cd apps/api && uv run --env-file ../../.env python -m app.backup run)
else
  echo "== no backup: the server is not running yet, or JNN_BACKUP_PUBLIC_KEY is empty"
fi
printf '== new code: %s -> ' "$(git rev-parse --short HEAD)"
git pull --ff-only --quiet
git rev-parse --short HEAD
echo "== start"
scripts/live.sh up -d --build --wait --wait-timeout 600
echo "== checks"
JNN_DOMAIN="$(setting JNN_DOMAIN)" bash scripts/live-test.sh
