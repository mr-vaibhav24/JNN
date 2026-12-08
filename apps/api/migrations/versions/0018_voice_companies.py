"""Outside companies for Neha's brain, ears or voice, for the test site only (JNN-069)."""

from migrations.helpers import run, run_file

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "20_voice_companies.sql",
        "8373766c967b1d76eb01a14aab2522c610f3766c405e9dcebfb65df71612b30c",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
