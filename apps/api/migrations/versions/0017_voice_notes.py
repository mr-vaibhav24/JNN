"""Voice notes in staff chats."""

from migrations.helpers import run, run_file

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "19_voice_notes.sql",
        "9d5a8d758870219520e5126f212d2bfb908c10097ec7300186d55a3b28cea30e",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
