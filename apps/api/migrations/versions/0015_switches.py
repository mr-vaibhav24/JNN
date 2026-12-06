"""Switches a developer admin can turn on and off, like Neha."""

from migrations.helpers import run, run_file

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "17_switches.sql",
        "21c20e56984dcf306a8cbffcd35c406968054e8fc98f617dc9b5b7bfbf8b82dd",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
