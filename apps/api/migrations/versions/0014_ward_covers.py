"""Cover pictures of a ward's own page, chosen by its Parshad."""

from migrations.helpers import run, run_file

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "16_ward_covers.sql",
        "04cb5f5bbb69f0436f771b75d7bdac0860e39933c681769ea49a641b83853916",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
