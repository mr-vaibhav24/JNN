"""Worker team management."""

from migrations.helpers import run, run_file

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "08_workers.sql",
        "6be85fadd79a723941bdee132acda2462d4b7561833bfc1a490fcbb652919ce7",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
