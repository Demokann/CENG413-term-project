from logging.config import fileConfig

from alembic import context
from sqlalchemy import text

from app.db import get_engine
from app.models import Base

fileConfig(context.config.config_file_name)

with get_engine().connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        if connection.dialect.name == "postgresql":
            # Several replicas may start at once; only one migrates at a time.
            connection.execute(text("SELECT pg_advisory_xact_lock(413413)"))
        context.run_migrations()
