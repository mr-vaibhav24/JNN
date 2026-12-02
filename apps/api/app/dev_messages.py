"""Developer PC only: shows alerts that are waiting, with the citizen's approval links.

Real sending comes with JNN-024 and JNN-042. Run: python -m app.dev_messages
"""

import os

import psycopg
from sqlalchemy.engine import make_url

from app.config import Settings
from app.security import Vault


def main() -> None:
    settings = Settings()
    if settings.environment == "production":
        raise SystemExit("Not allowed in production.")
    vault = Vault(settings)
    url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False)) as db:
        rows = db.execute(
            "SELECT n.template, t.ticket_code, a.link_nonce FROM jnn.notifications n"
            " JOIN jnn.tickets t ON t.id = n.ticket_id"
            " LEFT JOIN jnn.approval_requests a ON a.ticket_id = t.id AND a.decision IS NULL"
            "   AND n.template IN ('APPROVAL_REQUEST', 'APPROVAL_REMINDER')"
            " WHERE n.sent_at IS NULL ORDER BY n.id DESC LIMIT 20"
        ).fetchall()
    for template, code, nonce in rows:
        link = f"  {settings.site_url}/approve/{vault.link_token(nonce)}" if nonce else ""
        print(f"{code}  {template}{link}")


if __name__ == "__main__":
    main()
