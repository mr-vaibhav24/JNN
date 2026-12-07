"""Empties the counters of the rate limits, between groups of page tests. Page tests only.

The page tests log in more often than one person would in 15 minutes, from one address.
The limits themselves are tested in apps/api/tests. Run from apps/api."""

import os

import psycopg
from sqlalchemy.engine import make_url

if os.environ.get("JNN_ENVIRONMENT") != "development":
    raise SystemExit("only for development")
url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
with psycopg.connect(url.render_as_string(hide_password=False)) as db:
    db.execute("DELETE FROM jnn.rate_limits")
