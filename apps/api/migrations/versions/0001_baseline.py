"""First version of the database, from database/01, 02 and 03."""

import hashlib
import os
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# These files are frozen. To change the database, add a new migration instead.
FILES = {
    "01_schema.sql": "4dcc8e3bf8139ace416184ec7761058eba0ee156bf5faafa326febd4ab8eae45",
    "02_functions.sql": "902584d6f508df47b8652f53b88d5ed7c20faec62d8fedcbe683921b3a93f8f6",
    "03_security.sql": "bc71e3727365c2a378606b8f326551120561ad0a56c94d624c475a618e96b4b4",
}


def sql_folder() -> Path:
    default = Path(__file__).resolve().parents[4] / "database"
    return Path(os.environ.get("JNN_SQL_DIR", default))


def upgrade() -> None:
    connection = op.get_bind().connection
    for name, expected in FILES.items():
        sql = (sql_folder() / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        if hashlib.sha256(sql.encode()).hexdigest() != expected:
            raise RuntimeError(f"{name} was changed. Add a new migration instead.")
        # Lines starting with "\" are psql commands, not SQL.
        lines = [line for line in sql.split("\n") if not line.startswith("\\")]
        with connection.cursor() as cursor:
            cursor.execute("\n".join(lines))
    with connection.cursor() as cursor:
        cursor.execute("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("The first version cannot be undone. Restore a backup instead.")
