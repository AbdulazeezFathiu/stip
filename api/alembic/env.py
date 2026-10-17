"""Stip's migrations. Tables live in the Postgres schema "stip" and Alembic keeps its own version
table there (stip.alembic_version), so Stip migrates independently of the other products sharing the
database. On SQLite (dev) the schema is mapped away and the version table is a plain one."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

from stip import models  # noqa: F401  (registers the tables)
from stip.config import get_settings
from stip.db import SCHEMA, Base, _normalise

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
url = _normalise(get_settings().database_url)
config.set_main_option("sqlalchemy.url", url)
target_metadata = Base.metadata
is_sqlite = url.startswith("sqlite")


_default_schema: list[str | None] = [None]


def include_name(name, type_, parent_names):
    # Only ever look at Stip's own schema; the other products' schemas are not ours to diff.
    # (If the database role is itself called "stip", Postgres makes "stip" the default schema and
    # Alembic reports it as None.)
    if type_ == "schema":
        return name == SCHEMA or (name is None and (is_sqlite or _default_schema[0] == SCHEMA))
    return True


def _configure(**kw) -> None:
    context.configure(
        target_metadata=target_metadata,
        include_schemas=not is_sqlite,
        include_name=include_name,
        version_table_schema=None if is_sqlite else SCHEMA,
        render_as_batch=is_sqlite,
        **kw,
    )


def run_migrations_offline() -> None:
    _configure(url=url, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = engine_from_config(config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.",
                                poolclass=pool.NullPool)
    if is_sqlite:
        engine = engine.execution_options(schema_translate_map={SCHEMA: None})
    with engine.connect() as connection:
        if not is_sqlite:
            connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
            connection.commit()
            _default_schema[0] = connection.dialect.default_schema_name
        _configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
