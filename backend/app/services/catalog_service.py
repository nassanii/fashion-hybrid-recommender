import logging
import os
import time
from typing import List, Optional, Tuple

import pandas as pd

from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class CatalogService:
    """
    Catalog Service
    ----------------------------------------------------
    Responsible for product data only: each product's details, whether it can be displayed,
    and catalog pages ordered by popularity. Has nothing to do with the recommendation models.
    """

    def __init__(self):
        self.is_ready = False
        self.load_catalog()

    def load_catalog(self):
        """
        Load the product data once, when the service starts
        """
        logger.info("Loading product catalog...")
        t0 = time.time()

        # 1. Fast in-memory dict of product details (186k items)
        products_path = os.path.join(settings.PROCESSED_DIR, "products.parquet")
        df_products = pd.read_parquet(products_path)
        # Price is stored as float32, so it shows 9.989999771118164 instead of 9.99: cast it and round to 2 decimals
        df_products["price"] = df_products["price"].astype("float64").round(2)
        self.product_meta_dict = df_products.drop_duplicates("item_id").set_index("item_id")[
            ["title", "brand", "price", "price_is_estimated", "image_url"]
        ].to_dict("index")

        # 2. Popularity order: read only the item_id column from the popularity table (already sorted)
        pop_path = os.path.join(settings.MODELS_DIR, "popularity_baseline.parquet")
        popularity_order = pd.read_parquet(pop_path, columns=["item_id"])["item_id"]

        # 3. Ids of displayable products, ordered by popularity (computed once)
        self.catalog_item_ids = [
            item_id
            for item_id in popularity_order
            if item_id in self.product_meta_dict
            and self.is_displayable(self.product_meta_dict[item_id])
        ]

        self.is_ready = True
        elapsed = time.time() - t0
        logger.info(
            f"Catalog loaded in {elapsed:.2f}s | Products: {len(self.product_meta_dict):,} | "
            f"Displayable: {len(self.catalog_item_ids):,}"
        )

    def get_meta(self, item_id: str) -> Optional[dict]:
        """
        Raw data of a product as stored in the file, or None if it does not exist
        """
        return self.product_meta_dict.get(item_id)

    def is_displayable(self, meta: dict, min_price: float = settings.MIN_PRICE) -> bool:
        """
        A product is displayable if it has a title, an image, and a price of at least min_price.
        The single source of this rule: the catalog and the recommender both use it.
        """
        title = meta.get("title")
        image_url = meta.get("image_url")
        price = meta.get("price")

        if not title or pd.isna(title):
            return False
        if not image_url or pd.isna(image_url):
            return False
        if price is None or pd.isna(price) or float(price) < min_price:
            return False
        return True

    def get_product(self, item_id: str) -> Optional[dict]:
        """
        Details of one product, or None if it does not exist or is not displayable
        """
        meta = self.get_meta(item_id)
        if meta is None or not self.is_displayable(meta):
            return None
        return {"item_id": item_id, **meta}

    def get_products_page(self, limit: int, offset: int) -> Tuple[List[dict], int]:
        """
        One catalog page ordered by popularity, with the total number of products
        """
        page_ids = self.catalog_item_ids[offset:offset + limit]
        items = [self.get_product(item_id) for item_id in page_ids]
        return items, len(self.catalog_item_ids)
