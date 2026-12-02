"""Consent, deletion and keep-times."""

from migrations.helpers import run, run_file

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "07_privacy.sql",
        "b3d3e136a5128078317ae5ac2aa27cf93bb0bd9e3365492c6cb3c5d1eb019c04",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
