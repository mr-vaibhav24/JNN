"""The owner's own voice saying the 10 made-up test sentences, test site only (JNN-029, 069)."""

from migrations.helpers import run, run_file

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "22_test_recordings.sql",
        "037cb344cab1f19ef819dbaecd13084a037e1112f13e6638921aa4f25b84889e",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
