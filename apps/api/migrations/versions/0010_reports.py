"""Daily files for workers and calls, and Neha's numbers."""

from migrations.helpers import run, run_file

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "12_reports.sql",
        "050ea2e84fd65b9e1c7e7ae12d2e6ee1879549fe77887743cc0114e3d00abfeb",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
