"""Comparing the outside companies with our own models, for the test site only (JNN-069)."""

from migrations.helpers import run, run_file

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "21_compare_companies.sql",
        "3285f726e727cf72f5f46da71dfc7b96ff5dd040eed743f18beabaa48fc5d204",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
