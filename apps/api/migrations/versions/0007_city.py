"""Parshads, goals, events and public numbers."""

from migrations.helpers import run, run_file

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "09_city.sql",
        "285813e75976f06511af2bd7e92bf05c54cf550b25d82193139370bb66021d6f",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
