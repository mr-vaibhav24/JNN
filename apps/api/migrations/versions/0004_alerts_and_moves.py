"""Reliable alerts, and telling people about moved tickets."""

from migrations.helpers import run, run_file

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "06_alerts_and_moves.sql",
        "e7621d216381e25b7d70195bac3295b44ecc8a7761fd73f25a2dd9b48d97bc2c",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
