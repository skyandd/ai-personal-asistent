import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

from bot.db import Base
from bot import models  # noqa: F401 - import models for metadata


# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


target_metadata = Base.metadata


def get_url() -> str:
    app_env = os.getenv("APP_ENV", "prod").lower()
    if app_env in ("test", "testing"):
        return os.getenv("DATABASE_URL_TEST", os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@db:5432/postgres_test"))
    return os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@db:5432/postgres")


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()


