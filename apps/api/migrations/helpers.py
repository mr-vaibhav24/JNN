import hashlib
import os
from pathlib import Path

from alembic import op


def run_file(name: str, expected: str) -> None:
    """Runs one frozen SQL file from the database folder."""
    default = Path(__file__).resolve().parents[3] / "database"
    folder = Path(os.environ.get("JNN_SQL_DIR", default))
    sql = (folder / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    if hashlib.sha256(sql.encode()).hexdigest() != expected:
        raise RuntimeError(f"{name} was changed. Add a new migration instead.")
    run("\n".join(line for line in sql.split("\n") if not line.startswith("\\")))


def run(sql: str) -> None:
    with op.get_bind().connection.cursor() as cursor:
        cursor.execute(sql)
