"""What the owner actually said in each test recording, test site only (JNN-029, 069)."""

from migrations.helpers import run, run_file

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "23_test_recordings_said.sql",
        "8f70a85eae8b6c99e8fb53b58e1553a1bad14104e15cbefb92aefe67dc8867c4",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
