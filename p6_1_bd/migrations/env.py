"""Entorno de Alembic: solo modo online, sin modelos (las migraciones son SQL explícito)."""

from alembic import context
from sqlalchemy import create_engine

from ingestion.config import sqlalchemy_url

config = context.config
url = config.get_main_option("sqlalchemy.url") or sqlalchemy_url()

connectable = create_engine(url)
with connectable.connect() as connection:
    context.configure(connection=connection, target_metadata=None)
    with context.begin_transaction():
        context.run_migrations()
connectable.dispose()
