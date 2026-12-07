# Docker services
Start commands for a developer PC are in the main README. Ports open on this computer only.

# Live server
Step by step, from an empty server to the site at your own address: `docs/LIVE.md`.

In short: `scripts/server-check.sh`, then `node scripts/make-env.mjs`, then `scripts/live.sh up -d --build --wait`,
then `scripts/live-test.sh`. Later versions: `scripts/update.sh`. Backups on a timer: `infra/systemd`.

Never run the test data command (`app.seed_jaipur`) on the live server. The Nigam's complaint categories come from
`app.load_rules`, which the live setup runs by itself. The first admin: `python -m app.add_admin` (`docs/LIVE.md`, step 7).
