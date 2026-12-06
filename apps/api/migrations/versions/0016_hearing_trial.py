"""The switch for trying a new hearing model on real calls."""

from migrations.helpers import run, run_file

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_file(
        "18_hearing_trial.sql",
        "603748eb66aba3f6a8be0f65a689e4e3f1d1580b09b869048073c5e43294abee",
    )
    run("RESET search_path")


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
