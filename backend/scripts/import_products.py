"""
Import products.parquet into store.products.

Run once after creating the tables, and again whenever notebook 01 rebuilds products.parquet:
    python -m backend.scripts.import_products
"""
import os
import time

import pandas as pd
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from backend.app.core.config import settings
from backend.app.db.database import SessionLocal, init_db
from backend.app.models import Product

# Columns of store.products, in the same order as the model
COLUMNS = ["item_id", "title", "brand", "price", "price_is_estimated", "image_url"]

# Rows sent to PostgreSQL per INSERT (186k rows in one statement would use a lot of memory)
BATCH_SIZE = 10_000


def load_products() -> pd.DataFrame:
    """
    Read products.parquet, keeping only the columns the table needs
    """
    path = os.path.join(settings.PROCESSED_DIR, "products.parquet")
    return pd.read_parquet(path, columns=COLUMNS)


def clean_products(df: pd.DataFrame) -> list[dict]:
    """
    Turn the DataFrame into rows ready for the database:
    - image_url "" (empty text) -> None, so it is stored as NULL
    - title missing (NaN) -> None
    - price rounded to 2 decimals (the parquet stores float32, e.g. 259.980011)
    Returns a list of dicts, one per product: {"item_id": ..., "title": ..., ...}
    """
    df["image_url"] = df["image_url"].replace("", None)
    df["price"] = df["price"].astype("float64").round(2)
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict("records")


def insert_products(rows: list[dict]) -> None:
    """
    Make store.products match the given rows, in one transaction:
    - upsert every row (insert new ids, update existing ones)
    - delete products that are no longer in the file
    Deleting everything first would fail once interactions reference products.
    """
    new_ids = {row["item_id"] for row in rows}
    with SessionLocal() as session, session.begin():
        for start in range(0, len(rows), BATCH_SIZE):
            stmt = insert(Product).values(rows[start:start + BATCH_SIZE])
            update_cols = {col: stmt.excluded[col] for col in COLUMNS if col != "item_id"}
            session.execute(stmt.on_conflict_do_update(index_elements=["item_id"], set_=update_cols))
        # Products dropped from the file (e.g. merged variants) go away,
        # unless an interaction still points at them, which raises an error
        old_ids = set(session.scalars(select(Product.item_id)))
        stale_ids = list(old_ids - new_ids)
        for start in range(0, len(stale_ids), BATCH_SIZE):
            batch = stale_ids[start:start + BATCH_SIZE]
            session.execute(delete(Product).where(Product.item_id.in_(batch)))
        print(f"Removed {len(stale_ids):,} products no longer in the file")


def main() -> None:
    t0 = time.perf_counter()
    init_db()
    df = load_products()
    rows = clean_products(df)
    insert_products(rows)
    print(f"Imported {len(rows):,} products in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
