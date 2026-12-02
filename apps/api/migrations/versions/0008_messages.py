"""Staff chat, surveys and daily export files."""

from migrations.helpers import run, run_file

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "10_messages.sql",
        "18cdf2f054599fb0112d3a8ae1cada3e9bec00579a9bec9956431ca25307c9c7",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
