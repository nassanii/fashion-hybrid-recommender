from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import settings
from backend.app.db.database import Base, get_db, init_db
from backend.app.main import app
from backend.app.models import Product

# Same PostgreSQL server, separate database: the tests never touch the real data
_REAL_URL = make_url(settings.DATABASE_URL)
TEST_DATABASE_URL = _REAL_URL.set(database=f"{_REAL_URL.database}_test")

test_engine = create_engine(TEST_DATABASE_URL)
TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)


def _create_test_database() -> None:
    """
    Create the test database if it does not exist yet.
    CREATE DATABASE cannot run inside a transaction, so this uses an AUTOCOMMIT connection
    to the server's default "postgres" database.
    """
    admin_engine = create_engine(TEST_DATABASE_URL.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": TEST_DATABASE_URL.database},
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE_URL.database}"'))
    admin_engine.dispose()


def _override_get_db() -> Iterator[Session]:
    """
    Replaces get_db during the tests: same shape, but the session points to the test database.
    (.NET equivalent: registering a different DbContext in a WebApplicationFactory)
    """
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session")
def client():
    # Fresh tables for every test run: drop what a previous run left, then create them again
    _create_test_database()
    init_db(test_engine)
    Base.metadata.drop_all(test_engine)
    init_db(test_engine)

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def db() -> Iterator[Session]:
    """
    A session on the test database, emptied before each test so tests do not depend on each other.
    """
    with test_engine.begin() as connection:
        connection.execute(text("TRUNCATE recsys.interactions, store.users, store.products RESTART IDENTITY CASCADE"))

    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def add_product(db):
    """
    Insert a product into the test database, so interactions can reference it (FK).
    Usage in a test: add_product("B00RLSCLJM")
    """

    def _add(item_id: str) -> None:
        db.add(Product(item_id=item_id, title="Test product", brand="Test brand", price=Decimal("10.00")))
        db.commit()

    return _add
