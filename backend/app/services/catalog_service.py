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
    مسؤول عن بيانات المنتجات فقط: تفاصيل كل منتج، وهل هو صالح للعرض،
    وصفحات الكتالوج مرتبة حسب الرواج. لا علاقة له بنماذج التوصية.
    """

    def __init__(self):
        self.is_ready = False
        self.load_catalog()

    def load_catalog(self):
        """تحميل بيانات المنتجات لمرة واحدة فقط عند إقلاع الخدمة"""
        logger.info("Loading product catalog...")
        t0 = time.time()

        # 1. قاموس تفاصيل السلع فائق السرعة في الذاكرة (186k Items)
        products_path = os.path.join(settings.PROCESSED_DIR, "products.parquet")
        df_products = pd.read_parquet(products_path)
        self.product_meta_dict = df_products.drop_duplicates("item_id").set_index("item_id")[
            ["title", "brand", "price", "image_url"]
        ].to_dict("index")

        # 2. ترتيب الرواج: نقرأ عمود item_id فقط من جدول الرواج (مرتب مسبقاً)
        pop_path = os.path.join(settings.MODELS_DIR, "popularity_baseline.parquet")
        popularity_order = pd.read_parquet(pop_path, columns=["item_id"])["item_id"]

        # 3. معرّفات المنتجات الصالحة للعرض، مرتبة حسب الرواج (تُحسب مرة واحدة)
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
        """البيانات الخام لمنتج كما هي في الملف، أو None إذا لم يوجد"""
        return self.product_meta_dict.get(item_id)

    def is_displayable(self, meta: dict) -> bool:
        """المنتج صالح للعرض إذا كان له عنوان وصورة وسعر"""
        title = meta.get("title")
        image_url = meta.get("image_url")
        price = meta.get("price")

        if not title or pd.isna(title):
            return False
        if not image_url or pd.isna(image_url):
            return False
        if price is None or pd.isna(price) or float(price) < settings.MIN_PRICE:
            return False
        return True

    def get_product(self, item_id: str) -> Optional[dict]:
        """تفاصيل منتج واحد، أو None إذا لم يوجد أو لم يكن صالحاً للعرض"""
        meta = self.get_meta(item_id)
        if meta is None or not self.is_displayable(meta):
            return None
        return {"item_id": item_id, **meta}

    def get_products_page(self, limit: int, offset: int) -> Tuple[List[dict], int]:
        """صفحة من الكتالوج مرتبة حسب الرواج، مع العدد الكلي للمنتجات"""
        page_ids = self.catalog_item_ids[offset : offset + limit]
        items = [self.get_product(item_id) for item_id in page_ids]
        return items, len(self.catalog_item_ids)
