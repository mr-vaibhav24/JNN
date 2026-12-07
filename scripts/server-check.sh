#!/usr/bin/env bash
# Run on a new server before the first start (docs/LIVE.md, step 2). It changes nothing.
# "need" must be fixed first; "note" is fine to start with.
set -u
cd "$(dirname "$0")/.."
need=0
ok() { echo "ok    $1"; }
note() { echo "note  $1"; }
missing() { echo "NEED  $1"; need=1; }
setting() { [ -f .env ] && grep -E "^$1=" .env | tail -1 | cut -d= -f2- | tr -d "'\""; }

[ "$(uname -s)" = Linux ] && ok "Linux" || missing "a Linux server (Ubuntu 24.04 is tried)"
if docker compose version >/dev/null 2>&1; then
  ok "Docker $(docker version -f '{{.Server.Version}}' 2>/dev/null) with compose"
else
  missing "Docker with compose: https://docs.docker.com/engine/install/ubuntu/"
fi
docker info >/dev/null 2>&1 || missing "Docker works for this user (sudo usermod -aG docker \$USER, then log in again)"
command -v git >/dev/null && ok "git" || missing "git (sudo apt install git)"
command -v uv >/dev/null && ok "uv, for backups" || missing "uv, for backups: curl -LsSf https://astral.sh/uv/install.sh | sh"
command -v node >/dev/null && ok "node, to make .env once" || note "node is only needed once, to make .env (or make .env on another computer)"

threads=$(nproc)
memory=$(awk '/MemTotal/ {print int($2 / 1048576 + 0.5)}' /proc/meminfo)
disk=$(df -BG --output=avail . | tail -1 | tr -dc 0-9)
[ "$threads" -ge 4 ] && ok "$threads threads" || missing "at least 4 threads (now $threads)"
[ "$memory" -ge 8 ] && ok "$memory GB memory" || missing "at least 8 GB memory (now $memory)"
[ "$disk" -ge 40 ] && ok "$disk GB free disk" || missing "at least 40 GB free disk (now $disk)"
if [ "$threads" -lt 12 ] || [ "$memory" -lt 16 ]; then
  note "Neha's voice wants 12 threads and 16 GB; with less, callers type to Neha"
fi
if command -v nvidia-smi >/dev/null && nvidia-smi -L >/dev/null 2>&1; then
  note "graphics card: $(nvidia-smi -L | head -1). The speech part is not built for it yet (docs/LIVE.md, step 9)"
else
  note "no graphics card: about 2 spoken calls at once on 12 threads (typed calls are not limited by this)"
fi

busy=$(ss -Hltn 2>/dev/null | awk '{print $4}' | grep -oE ':(80|443)$' | sort -u | tr '\n' ' ')
if [ -n "$busy" ] && ! docker ps --format '{{.Names}}' 2>/dev/null | grep -q traefik; then
  missing "ports 80 and 443 free (in use: $busy)"
else
  ok "ports 80 and 443"
fi

if [ ! -f .env ]; then
  missing ".env: node scripts/make-env.mjs (docs/LIVE.md, step 3)"
else
  [ "$(stat -c %a .env)" = 600 ] && ok ".env only for its owner" || missing ".env only for its owner: chmod 600 .env"
  domain=$(setting JNN_DOMAIN)
  [ -n "$(setting JNN_TLS_EMAIL)" ] && ok "JNN_TLS_EMAIL" || missing "JNN_TLS_EMAIL in .env (Let's Encrypt writes there when a certificate has a problem)"
  if [ -z "$domain" ]; then
    missing "JNN_DOMAIN in .env"
  else
    points=$(getent ahostsv4 "$domain" | awk '{print $1}' | sort -u | tr '\n' ' ')
    mine=$(hostname -I 2>/dev/null)
    if [ -z "$points" ]; then
      missing "$domain points nowhere yet: add an A record with this server's address (docs/LIVE.md, step 4)"
    elif printf '%s\n' $points | grep -qxF -f <(printf '%s\n' $mine); then
      ok "$domain points to this server ($points)"
    else
      note "$domain points to $points; this server has $mine. Fine if the provider puts the public address in front; otherwise fix the A record"
    fi
  fi
  [ -n "$(setting JNN_BACKUP_PUBLIC_KEY)" ] && ok "backup key" || missing "JNN_BACKUP_PUBLIC_KEY: make the backup key (docs/LIVE.md, step 6)"
  [ -n "$(setting JNN_WATCH_ALERT_URL)" ] && ok "alert address" || note "JNN_WATCH_ALERT_URL is empty: no message when something breaks"
  [ "$(setting JNN_ENVIRONMENT)" = development ] && note "JNN_ENVIRONMENT=development in .env is fine: the live files set production"
fi
[ -d backups ] && ok "backups folder" || missing "a backups folder: mkdir -p backups"

if [ "$need" = 0 ]; then echo "Ready. Next: scripts/live.sh up -d --build --wait"; else echo "Fix the NEED lines first."; fi
exit "$need"
