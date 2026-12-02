"""Login, guest photos, tracking, approval and alerts."""

from migrations.helpers import run, run_file

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "04_accounts_and_guest.sql",
        "65ddebd48004bb72562cc2f325053653d1322af37e2314816c481a71de7dd969",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
