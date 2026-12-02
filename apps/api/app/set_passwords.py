"""Lets the limited accounts log in, using the passwords in the database URLs.

Run after migrations: python -m app.set_passwords
"""

import os

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

ACCOUNTS = {
    "jnn_app": "JNN_APP_DATABASE_URL",
    "jnn_public": "JNN_PUBLIC_DATABASE_URL",
    "jnn_jobs": "JNN_JOBS_DATABASE_URL",
    "jnn_auth": "JNN_AUTH_DATABASE_URL",
}


def main() -> None:
    admin = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
    with psycopg.connect(admin.render_as_string(hide_password=False)) as connection:
        for account, variable in ACCOUNTS.items():
            url = make_url(os.environ[variable])
            if url.username != account or not url.password or len(url.password) < 20:
                raise SystemExit(f"{variable} needs user {account} and a long password")
            connection.execute(
                sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(account), sql.Literal(url.password)
                )
            )
    print("Passwords are set.")


if __name__ == "__main__":
    main()
