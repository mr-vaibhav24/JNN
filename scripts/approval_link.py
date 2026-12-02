"""Prints the approval page address of one complaint. Page tests only. Run from apps/api."""

import os
import sys

import psycopg
from app.config import Settings
from app.security import Vault
from sqlalchemy.engine import make_url

if os.environ.get("JNN_ENVIRONMENT") != "development":
    raise SystemExit("only for development")
url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
with psycopg.connect(url.render_as_string(hide_password=False)) as db:
    row = db.execute(
        "SELECT a.link_nonce FROM jnn.approval_requests a JOIN jnn.tickets t ON t.id = a.ticket_id"
        " WHERE t.ticket_code = %s AND a.decision IS NULL",
        (sys.argv[1],),
    ).fetchone()
if row is None:
    raise SystemExit("no open approval")
print("/approve/" + Vault(Settings()).link_token(row[0]))
