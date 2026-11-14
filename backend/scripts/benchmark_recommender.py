import time

import numpy as np

from backend.app.services.catalog_service import CatalogService
from backend.app.services.recommender_service import RecommenderService
from backend.app.services.retrieval_service import RetrievalService


SCENARIOS = {
    "cold_start": {},
    "home_feed": {"user_id": "A2RYJBGBV98W7P"},
    "similar_items": {"current_item_id": "B00RLSCLJM"},
    "user_and_item": {"user_id": "A2RYJBGBV98W7P", "current_item_id": "B00RLSCLJM"},
}

RUNS = 200


# إنشاء الخدمات الثلاث، كما في lifespan داخل main.py
# Create the three services, same as lifespan in main.py
catalog = CatalogService()
retrieval = RetrievalService()
recommender = RecommenderService(catalog, retrieval)


for name, params in SCENARIOS.items():
    timings_ms = []
    for _ in range(RUNS):
        start = time.perf_counter()
        recommender.get_recommendations(**params)
        timings_ms.append((time.perf_counter() - start) * 1000)

    mean = np.mean(timings_ms)
    p95 = np.percentile(timings_ms, 95)
    print(f"{name:15} | mean {mean:6.2f} ms | p95 {p95:6.2f} ms")
