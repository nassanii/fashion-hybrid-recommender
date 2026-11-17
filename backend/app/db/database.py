from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.app.core.config import settings

# The engine owns the connection pool to PostgreSQL. One per application.
# pool_pre_ping: test a connection before using it, so a restarted database does not break requests
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# Factory for sessions. A session is one "conversation" with the database:
# it collects changes and sends them together on commit().
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Names of the PostgreSQL schemas used by the models (see DOCS/DATABASE_DESIGN.md)
SCHEMAS = ("store", "recsys")


class Base(DeclarativeBase):
    """
    Parent class of every table model. SQLAlchemy collects all subclasses in Base.metadata,
    which is what creates the tables.
    """


def init_db(bind: Engine = engine) -> None:
    """
    Create the PostgreSQL schemas and all tables, if they do not exist yet.
    Safe to run on every startup: existing tables and their data are never changed.
    `bind` is the database to set up: the real one by default, the test one in the tests.
    """
    # Importing the models registers every table in Base.metadata
    import backend.app.models  # noqa: F401

    # One transaction: either everything is created, or nothing is
    with bind.begin() as connection:
        # Schemas first: a table cannot be created inside a schema that does not exist
        for schema in SCHEMAS:
            connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
        Base.metadata.create_all(connection)


def get_db() -> Iterator[Session]:
    """
    FastAPI dependency: one session per request, always closed after the response.
    (.NET equivalent: a DbContext registered as Scoped)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
