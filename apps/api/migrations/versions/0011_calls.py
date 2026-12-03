"""Call-back requests and reminder calls."""

from migrations.helpers import run, run_file

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "13_calls.sql",
        "a470e8bf7de39e362185121bae1ec0207fcc56dd12155e75fa5ebee95700f65b",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
