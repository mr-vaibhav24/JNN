"""Calls with Neha and corrected transcripts."""

from migrations.helpers import run, run_file

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "11_neha.sql",
        "287ac919760ba5469e9b3e1ea6595b9b223037f38ea089d1bcc3deaaa5f9cc85",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
