import logging
import time
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from backend.app.core.config import settings
from backend.app.services.catalog_service import CatalogService
from backend.app.services.retrieval_service import RetrievalService

logger = logging.getLogger(__name__)

# أسماء تعني "ماركة غير معروفة" في البيانات: لا نطبّق عليها حد الماركات،
# لأنها منتجات من بائعين مختلفين وليست ماركة واحدة
UNKNOWN_BRANDS = {"Generic", "Generic / Unknown"}


def normalize_title(title: str) -> str:
    """توحيد العنوان للمقارنة: أحرف صغيرة ومسافات موحدة"""
    return " ".join(title.strip().lower().split())

class RecommenderService:
    """
    Recommender Service (The 5-Stage Hybrid Funnel)
    ----------------------------------------------------
    القمع الخماسي فقط: يختار الأوزان حسب السيناريو، ويطلب المرشحين من
    RetrievalService، ويدمجهم ويرتبهم، ثم يطبق قواعد العمل باستخدام CatalogService.
    لا يحمّل أي ملفات بنفسه: الخدمتان تُعطيان له من الخارج (Dependency Injection).
    """

    def __init__(self, catalog_service: CatalogService, retrieval_service: RetrievalService):
        self.catalog = catalog_service
        self.retrieval = retrieval_service

    @property
    def is_ready(self) -> bool:
        """القمع جاهز فقط إذا كانت الخدمتان اللتان يعتمد عليهما جاهزتين"""
        return self.catalog.is_ready and self.retrieval.is_ready

    def get_recommendations(
        self,
        user_id: Optional[str] = None,
        current_item_id: Optional[str] = None,
        top_k: int = settings.DEFAULT_TOP_K,
        session_exclude_ids: Optional[List[str]] = None,
        purchased_item_ids: Optional[List[str]] = None,
        out_of_stock_ids: Optional[List[str]] = None,
        max_per_brand: int = settings.MAX_PER_BRAND,
        min_price: float = settings.MIN_PRICE,
    ) -> Tuple[List[dict], dict]:
        """
        واجهة القمع الخماسي المعتمدة للإنتاج (5-Stage Production Recommender)
        """
        t_start = time.time()
        session_exclude = set(session_exclude_ids or [])
        out_of_stock = set(out_of_stock_ids or [])
        purchased = set(purchased_item_ids or [])

        if current_item_id:
            session_exclude.add(current_item_id)

        is_known_user = self.retrieval.knows_user(user_id)
        has_current_item = self.retrieval.knows_item(current_item_id)

        # -------------------------------------------------------------
        # الأوزان التكيفية المعتمدة (Optimal Grid Search Weights)
        # -------------------------------------------------------------
        if is_known_user and has_current_item:
            alpha, beta, gamma = 0.60, 0.30, 0.10  # Context Heavy (أعلى دقة و NDCG)
            scenario = "Registered User + Active Item"
        elif is_known_user and not has_current_item:
            alpha, beta, gamma = 0.85, 0.00, 0.15  # Home Feed لمستخدم مسجل
            scenario = "Registered User (Home Feed)"
        elif not is_known_user and has_current_item:
            alpha, beta, gamma = 0.00, 0.75, 0.25  # زائر مجهول يتصفح قطعة
            scenario = "Cold Start User + Active Item"
        else:
            alpha, beta, gamma = 0.00, 0.00, 1.00  # زائر جديد كلياً
            scenario = "Pure Cold Start (Global Popularity)"

        # STAGE 1: Candidate Generation (Retrieval Pool)
        pool_size = settings.CANDIDATE_POOL_SIZE
        cf_pool = self.retrieval.retrieve_cf_candidates(user_id, pool_size) if alpha > 0 else {}
        cb_pool = self.retrieval.retrieve_cb_candidates(current_item_id, pool_size) if beta > 0 else {}
        pop_pool = self.retrieval.retrieve_pop_candidates(pool_size) if gamma > 0 else {}
        candidate_pool = set(cf_pool.keys()) | set(cb_pool.keys()) | set(pop_pool.keys())

        # STAGE 2: Adaptive Linear Fusion
        fused_candidates = []
        for item in candidate_pool:
            s_cf = cf_pool.get(item, 0.0)
            s_cb = cb_pool.get(item, 0.0)
            s_pop = pop_pool.get(item, self.retrieval.normalized_pop_score(item))
            base_score = (alpha * s_cf) + (beta * s_cb) + (gamma * s_pop)
            fused_candidates.append({
                "item_id": item,
                "base_score": base_score,
                "cf_score": s_cf,
                "cb_score": s_cb,
                "pop_score": s_pop,
            })

        # STAGE 3: Contextual Re-Ranking & Session Deduplication
        ranked_candidates = []
        for cand in fused_candidates:
            item = cand["item_id"]
            if item in session_exclude:
                continue
            quality_boost = 1.0 + (0.05 * cand["pop_score"])
            boosted = (cand["base_score"] * quality_boost) / 1.05
            cand["final_score"] = float(np.clip(boosted, 0.0, 1.0))
            ranked_candidates.append(cand)

        ranked_candidates.sort(key=lambda x: x["final_score"], reverse=True)

        # STAGE 4: Strict Business Rules & Title Deduplication
        valid_items = []
        brand_counts = {}
        seen_titles = set()

        # نضيف عنوان المنتج الحالي، كي لا نوصي بنسخة مكررة منه برقم مختلف
        current_meta = self.catalog.get_meta(current_item_id) if current_item_id else None
        if current_meta and isinstance(current_meta.get("title"), str):
            seen_titles.add(normalize_title(current_meta["title"]))

        for cand in ranked_candidates:
            item = cand["item_id"]
            meta = self.catalog.get_meta(item)
            if meta is None:
                continue

            title = meta.get("title", "")
            image_url = meta.get("image_url", "")
            price = meta.get("price", None)

            if not title or pd.isna(title) or not image_url or pd.isna(image_url):
                continue
            if price is None or pd.isna(price) or float(price) < min_price:
                continue
            if item in out_of_stock or item in purchased:
                continue

            # استبعاد تطابق العناوين والخيارات المكررة
            norm_title = normalize_title(title)
            if norm_title in seen_titles:
                continue

            # نافذة تنوع الماركات
            brand = meta.get("brand", "Generic")
            if brand_counts.get(brand, 0) >= max_per_brand and brand not in UNKNOWN_BRANDS:
                continue

            seen_titles.add(norm_title)
            brand_counts[brand] = brand_counts.get(brand, 0) + 1
            cand["title"] = title
            cand["brand"] = brand
            cand["price"] = float(price)
            cand["image_url"] = image_url
            valid_items.append(cand)

        # STAGE 5: Final Top-K Slice & Delivery
        top_items = valid_items[:top_k]
        # إنذار وليس خطأ: الطلب نجح لكن بنتائج أقل من المطلوب (القواعد رمت مرشحين كثيرين).
        # إذا تكرر في الـ log، فهذا دليل أننا نحتاج CANDIDATE_POOL_SIZE أكبر.
        if len(top_items) < top_k:
            logger.warning(
                f"Returned {len(top_items)} of {top_k} requested items | scenario: {scenario}"
            )
        latency_ms = round((time.time() - t_start) * 1000, 2)

        results = [
            {
                "item_id": it["item_id"],
                "title": it["title"],
                "brand": it["brand"],
                "price": it["price"],
                "image_url": it["image_url"],
                "hybrid_score": round(it["final_score"], 4),
                "cf_score": round(it["cf_score"], 4),
                "cb_score": round(it["cb_score"], 4),
                "pop_score": round(it["pop_score"], 4),
            }
            for it in top_items
        ]

        metadata = {
            "scenario": scenario,
            "weights": {"alpha_cf": alpha, "beta_cb": beta, "gamma_pop": gamma},
            "candidates_evaluated": len(candidate_pool),
            "latency_ms": latency_ms,
        }
        return results, metadata
