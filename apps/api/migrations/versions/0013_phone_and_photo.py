"""Telephone calls, sound recordings, the photo of a Parshad, and the map of all wards."""

from migrations.helpers import run, run_file

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "15_phone_and_photo.sql",
        "1a1fcee36625657e8cf201c9d3405251aa5c83826a3a8429d875483d014b9ca9",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
