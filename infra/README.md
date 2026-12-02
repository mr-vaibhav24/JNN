# Docker services
Start commands for a developer PC are in the main README. Ports open on this computer only.

# Live server
One Linux computer with Docker, and a domain that points to it. Ports 80 and 443 open; nothing else.

1. `node scripts/make-env.mjs`, then set `JNN_DOMAIN` and `JNN_TLS_EMAIL` in `.env`. Keep a copy of `.env` in a safe place. Run `mkdir -p backups`.
2. `docker compose --env-file .env -f infra/docker-compose.yml -f infra/docker-compose.live.yml up -d --build --wait`
   - makes the tables, starts everything, and gets the HTTPS certificate by itself.
   - the same command also installs a new version.
3. Put a backup on a timer (main README, "Backups").
4. Set `JNN_WATCH_ALERT_URL` to get a message when the server, Neha, the website, the disk or the backup has a problem.
   Without it, see `docker compose ... logs watch`.

Never run the test data command (`app.seed_jaipur`) on the live server.

Optional settings (SMS, WhatsApp, `JNN_NEHA_MINUTE_COST`) go in `.env.live`, never in git.

**Not ready for real citizens yet:** see "Left to do" in `docs/ROADMAP.md` (official ward data, permission, consent words, outside security test).
