"""Job queue for reminders. Only the jobs account may use it."""

from migrations.helpers import run, run_file

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run("CREATE SCHEMA jobs; REVOKE ALL ON SCHEMA jobs FROM PUBLIC; SET search_path = jobs")
    run_file(
        "05_job_queue.sql",
        "f0e81e730bc5cc19f83d9409c2a8b5e784789043f28673baded4ce494581125e",
    )
    run(
        "GRANT USAGE ON SCHEMA jobs TO jnn_jobs;"
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA jobs TO jnn_jobs;"
        "GRANT USAGE ON ALL SEQUENCES IN SCHEMA jobs TO jnn_jobs;"
        "RESET search_path"
    )


def downgrade() -> None:
    raise RuntimeError("Write a new migration instead of undoing this one.")
