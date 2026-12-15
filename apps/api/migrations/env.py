from alembic import context
from sqlalchemy import create_engine

from app.core.settings import settings

url = settings.database_url.get_secret_value().replace(
    "postgresql://", "postgresql+psycopg://", 1
)
with create_engine(url, hide_parameters=True).connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
