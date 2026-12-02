import os

from alembic import context
from sqlalchemy import create_engine, pool


def run() -> None:
    url = os.environ.get("JNN_MIGRATION_DATABASE_URL")
    if not url:
        raise SystemExit("JNN_MIGRATION_DATABASE_URL is not set")
    engine = create_engine(url, poolclass=pool.NullPool, hide_parameters=True)
    with engine.connect() as connection:
        context.configure(connection=connection, version_table_schema="public")
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Run migrations against a real database.")
run()
