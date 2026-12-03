"""Deadlines, working hours and holidays."""

from migrations.helpers import run, run_file

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "14_office.sql",
        "7586263802fd35b7e74f59779ee97c6f216aa2a1d854cbc1e4a62d6322463502",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
