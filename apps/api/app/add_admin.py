"""Makes the first admin account on a new server, or gives an admin a new password.

Run on the server (docs/LIVE.md): python -m app.add_admin NIGAM_ADMIN "Full name" 98XXXXXXXX
The password is typed twice and never shown. Parshads and workers are added on the website.
"""

import argparse
import getpass
import os
from typing import Any, Literal

import psycopg
from sqlalchemy.engine import make_url

from app.security import clean_mobile, hash_password

Role = Literal["DEV_ADMIN", "NIGAM_ADMIN"]
SHORTEST = 12


def add(
    db: psycopg.Connection[Any],
    role: Role,
    name: str,
    mobile: str,
    email: str | None,
    password: str,
) -> str:
    """Returns what was done. Never turns a Parshad or a worker into an admin."""
    phone = clean_mobile(mobile)
    if phone is None:
        raise SystemExit("The mobile number must be an Indian mobile number.")
    if len(password) < SHORTEST:
        raise SystemExit(f"The password needs at least {SHORTEST} letters.")
    if not name.strip():
        raise SystemExit("The name is empty.")
    db.execute("SET search_path = jnn, public")
    row = db.execute("SELECT role FROM users WHERE phone = %s", (phone,)).fetchone()
    hashed = hash_password(password)
    if row is None:
        db.execute(
            "INSERT INTO users(role, full_name, phone, email, password_hash)"
            " VALUES (%s, %s, %s, %s, %s)",
            (role, name.strip(), phone, email.strip().lower() if email else None, hashed),
        )
        return f"Added {role} {phone}."
    if row[0] not in ("DEV_ADMIN", "NIGAM_ADMIN"):
        raise SystemExit("This number belongs to a Parshad or a worker. Nothing was changed.")
    db.execute(
        "UPDATE users SET password_hash = %s, is_active = true WHERE phone = %s", (hashed, phone)
    )
    return f"New password for {phone}."


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["DEV_ADMIN", "NIGAM_ADMIN"])
    parser.add_argument("name")
    parser.add_argument("mobile")
    parser.add_argument("--email")
    args = parser.parse_args()
    password = getpass.getpass("Password: ")
    if getpass.getpass("Password again: ") != password:
        raise SystemExit("The two passwords are not the same. Nothing was changed.")
    url = make_url(os.environ["JNN_MIGRATION_DATABASE_URL"]).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False)) as db:
        print(add(db, args.role, args.name, args.mobile, args.email, password))


if __name__ == "__main__":
    main()
