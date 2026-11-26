"""Alembic entry point. Migrations are hand-written (no ORM models), so autogenerate is off."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from roomcraft_api.config import get_settings

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)


def database_url() -> str:
    # Neon: migrate over the direct connection, not the PgBouncer pooler.
    settings = get_settings()
    url = settings.database_url_unpooled or settings.database_url
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


if context.is_offline_mode():
    context.configure(url=database_url(), literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with create_engine(database_url(), poolclass=pool.NullPool).connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
