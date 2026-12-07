#!/usr/bin/env bash
# Checks a running live setup. Run on the server, from the project folder (docs/LIVE.md).
# GitHub uses the made-up domain jnn.test; on the server give JNN_DOMAIN=your.domain.
set -u
D="${JNN_DOMAIN:-jnn.test}"
bad=0
check() { # name, wanted, got
  if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "::error::$1: wanted $2, got $3"; bad=1; fi
}
get() { curl -sk -o /dev/null -w '%{http_code}' --resolve "$D:443:127.0.0.1" --resolve "$D:80:127.0.0.1" "$@"; }

check "the website" 200 "$(get https://$D/login)"
check "the main server" 200 "$(get https://$D/api/v1/public/catalog)"
kinds=$(curl -sk --resolve "$D:443:127.0.0.1" "https://$D/api/v1/public/catalog" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["categories"]) > 0)')
check "the complaint categories are there" True "$kinds"
check "http goes to https" 301 "$(get http://$D/login | sed 's/308/301/')"
check "another domain gets nothing" 404 "$(get -H 'Host: other.invalid' https://$D/login)"
check "Neha's private door is closed" 404 "$(get -X POST https://$D/internal/neha/calls)"
check "API docs are closed" 404 "$(get https://$D/api/v1/docs)"
check "a page cannot be put in a frame" DENY "$(curl -skI --resolve "$D:443:127.0.0.1" https://$D/login | tr -d '\r' | awk -F': ' 'tolower($1)=="x-frame-options"{print $2}')"
check "a too big upload" 413 "$(head -c 17000000 /dev/zero | get -X POST --data-binary @- https://$D/api/v1/public/complaints)"
check "a live line to Neha" 101 "$(curl -sk -m 5 --http1.1 -o /dev/null -w '%{http_code}' --resolve "$D:443:127.0.0.1" -H 'Connection: Upgrade' -H 'Upgrade: websocket' -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: dGVzdGtleXRlc3RrZXkwMA==' -H "Origin: https://$D" https://$D/voice/call)"
# Only 80 and 443 may be open to other computers.
open=$(ss -Hltn | awk '{print $4}' | grep -vE '^(127\.|\[::1\]|\[::ffff:127\.)' | grep -oE '[0-9]+$' | sort -un | grep -E '^(80|443|3000|5432|6379|8000|8001|8080|8333|9333)$' | tr '\n' ' ')
check "open doors" "80 443 " "$open"
for c in api worker voice web; do
  id=$(docker ps -q --filter "label=com.docker.compose.service=$c")
  check "$c does not know the setup password" 0 "$(docker exec "$id" env | grep -cE '^(POSTGRES_PASSWORD|JNN_MIGRATION_DATABASE_URL)=')"
  check "$c does not run as root" no "$(docker exec "$id" id -u | sed 's/^0$/root/; s/^[0-9]*$/no/')"
done
for image in jnn-api jnn-voice jnn-web; do
  check "no .env in $image" "" "$(docker run --rm --entrypoint sh "$image" -c 'find / -xdev -name ".env*" -not -path "*/node_modules/*" 2>/dev/null')"
done
exit "$bad"
