import logging
import time
from typing import List, Optional, Tuple

import numpy as np

from backend.app.core.config import settings
from backend.app.services.catalog_service import CatalogService
from backend.app.services.retrieval_service import RetrievalService

logger = logging.getLogger(__name__)

# Labels that mean "unknown brand" in the data: the brand cap does not apply to them,
# because they are products from different sellers, not a single brand
UNKNOWN_BRANDS = {"Generic", "Generic / Unknown"}


def normalize_title(title: str) -> str:
    """
    Normalize a title for comparison: lowercase with single spaces
    """
    return " ".join(title.strip().lower().split())


def rank_candidates(candidates: List[dict]) -> List[dict]:
    """
    Sort candidates by final_score, highest first.
    Equal scores are ordered by item_id (A before B), so the order is the same on every server run.
    Returns a new sorted list.
    """
    ranked = sorted(candidates, key=lambda c: (-c["final_score"], c["item_id"]))
    return ranked


class RecommenderService:
    """
    Recommender Service (The 5-Stage Hybrid Funnel)
    ----------------------------------------------------
    The 5-stage funnel only: picks the weights per scenario, asks RetrievalService for
    candidates, fuses and ranks them, then applies the business rules using CatalogService.
    It loads no files itself: both services are given to it from outside (Dependency Injection).
    """

    def __init__(self, catalog_service: CatalogService, retrieval_service: RetrievalService):
        self.catalog = catalog_service
        self.retrieval = retrieval_service

    @property
    def is_ready(self) -> bool:
        """
        The funnel is ready only if both services it depends on are ready
        """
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
        Production entry point of the 5-stage funnel (5-Stage Production Recommender)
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
        # Adaptive weights per scenario (Optimal Grid Search Weights)
        # -------------------------------------------------------------
        if is_known_user and has_current_item:
            # Context heavy (highest precision and NDCG)
            alpha, beta, gamma = 0.60, 0.30, 0.10
            scenario = "Registered User + Active Item"
        elif is_known_user and not has_current_item:
            # Home feed for a registered user
            alpha, beta, gamma = 0.85, 0.00, 0.15
            scenario = "Registered User (Home Feed)"
        elif not is_known_user and has_current_item:
            # Anonymous visitor browsing an item
            alpha, beta, gamma = 0.00, 0.75, 0.25
            scenario = "Cold Start User + Active Item"
        else:
            # Brand-new visitor
            alpha, beta, gamma = 0.00, 0.00, 1.00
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

        ranked_candidates = rank_candidates(ranked_candidates)

        # STAGE 4: Strict Business Rules & Title Deduplication
        valid_items = []
        brand_counts = {}
        seen_titles = set()

        # Add the current item's title, so we never recommend a duplicate of it under a different id
        current_meta = self.catalog.get_meta(current_item_id) if current_item_id else None
        if current_meta and isinstance(current_meta.get("title"), str):
            seen_titles.add(normalize_title(current_meta["title"]))

        for cand in ranked_candidates:
            item = cand["item_id"]
            meta = self.catalog.get_meta(item)
            # Same displayability rule as the catalog (title, image, price >= min_price)
            if meta is None or not self.catalog.is_displayable(meta, min_price):
                continue

            title = meta["title"]
            image_url = meta["image_url"]
            price = meta["price"]

            if item in out_of_stock or item in purchased:
                continue

            # Skip matching titles and duplicate variants
            norm_title = normalize_title(title)
            if norm_title in seen_titles:
                continue

            # Brand diversity window
            brand = meta.get("brand", "Generic")
            if brand_counts.get(brand, 0) >= max_per_brand and brand not in UNKNOWN_BRANDS:
                continue

            seen_titles.add(norm_title)
            brand_counts[brand] = brand_counts.get(brand, 0) + 1
            cand["title"] = title
            cand["brand"] = brand
            cand["price"] = float(price)
            cand["price_is_estimated"] = bool(meta.get("price_is_estimated", False))
            cand["image_url"] = image_url
            valid_items.append(cand)

        # STAGE 5: Final Top-K Slice & Delivery
        top_items = valid_items[:top_k]
        # A warning, not an error: the request succeeded but with fewer results than requested
        # (the rules dropped many candidates).
        # If it keeps appearing in the log, that is evidence we need a larger CANDIDATE_POOL_SIZE.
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
                "price_is_estimated": it["price_is_estimated"],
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
