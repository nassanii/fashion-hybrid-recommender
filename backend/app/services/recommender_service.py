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
        exclude = set(session_exclude_ids or []) | set(out_of_stock_ids or []) | set(purchased_item_ids or [])
        if current_item_id:
            exclude.add(current_item_id)

        is_known_user = self.retrieval.knows_user(user_id)
        has_current_item = self.retrieval.knows_item(current_item_id)

        # -------------------------------------------------------------
        # Adaptive weights per scenario
        # -------------------------------------------------------------
        if is_known_user and has_current_item:
            alpha, beta, gamma = 0.60, 0.30, 0.10
            scenario = "Registered User + Active Item"
        elif is_known_user and not has_current_item:
            alpha, beta, gamma = 0.85, 0.00, 0.15
            scenario = "Registered User (Home Feed)"
        elif not is_known_user and has_current_item:
            alpha, beta, gamma = 0.00, 0.75, 0.25
            scenario = "Cold Start User + Active Item"
        else:
            alpha, beta, gamma = 0.00, 0.00, 1.00
            scenario = "Pure Cold Start (Global Popularity)"

        # Shared by both sections, so "for you" never repeats a title or overfills a brand
        seen_titles = set()
        brand_counts: dict = {}
        current_meta = self.catalog.get_meta(current_item_id) if current_item_id else None
        if current_meta and isinstance(current_meta.get("title"), str):
            seen_titles.add(normalize_title(current_meta["title"]))

        picks: List[dict] = []
        candidates_evaluated = 0

        # Product page for a known user (T-31, B-17): the first slots are anchored on the
        # current item. Candidates come only from content similarity; CF only re-ranks them.
        if scenario == "Registered User + Active Item":
            cb_anchor = self.retrieval.retrieve_cb_candidates(current_item_id, settings.ANCHOR_POOL_SIZE)
            cf_on_anchor = self.retrieval.score_cf_for_items(user_id, list(cb_anchor))
            similar = self._rank_and_filter(
                cf_on_anchor, cb_anchor, {}, (0.20, 0.70, 0.10),
                exclude, seen_titles, brand_counts, max_per_brand, min_price,
                limit=min(settings.SIMILAR_SLOTS, top_k), section="similar",
            )
            picks.extend(similar)
            exclude |= {p["item_id"] for p in similar}
            candidates_evaluated += len(cb_anchor)

        # STAGE 1: Candidate Generation for the "for you" slots
        pool_size = settings.CANDIDATE_POOL_SIZE
        cf_pool = self.retrieval.retrieve_cf_candidates(user_id, pool_size) if alpha > 0 else {}
        cb_pool = self.retrieval.retrieve_cb_candidates(current_item_id, pool_size) if beta > 0 else {}
        pop_pool = self.retrieval.retrieve_pop_candidates(pool_size) if gamma > 0 else {}
        candidates_evaluated += len(cf_pool.keys() | cb_pool.keys() | pop_pool.keys())

        picks.extend(self._rank_and_filter(
            cf_pool, cb_pool, pop_pool, (alpha, beta, gamma),
            exclude, seen_titles, brand_counts, max_per_brand, min_price,
            limit=top_k - len(picks), section="for_you",
        ))

        # STAGE 5: Delivery
        # A warning, not an error: the rules dropped many candidates.
        # If it keeps appearing in the log, CANDIDATE_POOL_SIZE needs to grow.
        if len(picks) < top_k:
            logger.warning(f"Returned {len(picks)} of {top_k} requested items | scenario: {scenario}")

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
                "section": it["section"],
            }
            for it in picks
        ]
        metadata = {
            "scenario": scenario,
            "weights": {"alpha_cf": alpha, "beta_cb": beta, "gamma_pop": gamma},
            "candidates_evaluated": candidates_evaluated,
            "latency_ms": round((time.time() - t_start) * 1000, 2),
        }
        return results, metadata

    def _rank_and_filter(
        self,
        cf_pool: dict,
        cb_pool: dict,
        pop_pool: dict,
        weights: Tuple[float, float, float],
        exclude: set,
        seen_titles: set,
        brand_counts: dict,
        max_per_brand: int,
        min_price: float,
        limit: int,
        section: str,
    ) -> List[dict]:
        """
        Stages 2-4 for one section: fuse the pools, re-rank, apply the business rules,
        and stop once `limit` items pass. seen_titles and brand_counts are updated in place,
        so a later section respects what an earlier one already picked.
        """
        if limit <= 0:
            return []
        alpha, beta, gamma = weights

        # STAGE 2 + 3: fusion and quality boost
        candidates = []
        for item in (cf_pool.keys() | cb_pool.keys() | pop_pool.keys()) - exclude:
            s_cf = cf_pool.get(item, 0.0)
            s_cb = cb_pool.get(item, 0.0)
            s_pop = pop_pool.get(item, self.retrieval.normalized_pop_score(item))
            base_score = (alpha * s_cf) + (beta * s_cb) + (gamma * s_pop)
            boosted = (base_score * (1.0 + 0.05 * s_pop)) / 1.05
            candidates.append({
                "item_id": item,
                "final_score": float(np.clip(boosted, 0.0, 1.0)),
                "cf_score": s_cf,
                "cb_score": s_cb,
                "pop_score": s_pop,
                "section": section,
            })

        # STAGE 4: business rules, title dedup, brand diversity
        picked = []
        for cand in rank_candidates(candidates):
            meta = self.catalog.get_meta(cand["item_id"])
            # Same displayability rule as the catalog (title, image, price >= min_price)
            if meta is None or not self.catalog.is_displayable(meta, min_price):
                continue
            norm_title = normalize_title(meta["title"])
            if norm_title in seen_titles:
                continue
            brand = meta.get("brand", "Generic")
            if brand_counts.get(brand, 0) >= max_per_brand and brand not in UNKNOWN_BRANDS:
                continue

            seen_titles.add(norm_title)
            brand_counts[brand] = brand_counts.get(brand, 0) + 1
            cand.update({
                "title": meta["title"],
                "brand": brand,
                "price": float(meta["price"]),
                "price_is_estimated": bool(meta.get("price_is_estimated", False)),
                "image_url": meta["image_url"],
            })
            picked.append(cand)
            if len(picked) == limit:
                break
        return picked
