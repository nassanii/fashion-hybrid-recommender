import os
from pydantic import BaseModel


def _parse_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


class Settings(BaseModel):
    PROJECT_NAME: str = "Fashion E-Commerce Recommendation Engine API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Origins allowed to call the API from a browser (CORS)
    CORS_ORIGINS: list[str] = _parse_cors_origins()
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
        # Rate limiting: requests allowed per client IP, per route
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
    RATE_LIMIT_DEFAULT: str = os.getenv("RATE_LIMIT_DEFAULT", "60/minute")

    # Resolve the project root path dynamically
    BASE_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

    # Paths to the AI data and model files
    MODELS_DIR: str = os.path.join(BASE_DIR, "ai", "models")
    PROCESSED_DIR: str = os.path.join(BASE_DIR, "ai", "data", "processed")

    # PostgreSQL connection (the docker-compose "db" service). Read from the environment so
    # production can use its own server and password without changing the code.
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://recommender:recommender_dev@localhost:5432/fashion_recommender",
    )

    # Operating constants of the 5-stage funnel
    DEFAULT_TOP_K: int = 10
    # Largest top_k a client may request from /recommendations
    MAX_TOP_K: int = 50
    # Candidates taken from each model in stage 1. T-05 measurement: in cold start, 61 of 100
    # survive the business rules, enough for top_k=50. Raise it if "Returned X of Y" warnings appear in the log.
    CANDIDATE_POOL_SIZE: int = 100
    MAX_PER_BRAND: int = 2
    # Product page for a known user: the first slots are "similar to this item" (T-31)
    SIMILAR_SLOTS: int = 5
    # The similar slots pick from a larger content pool, so CF has more to re-rank
    ANCHOR_POOL_SIZE: int = 200
    MIN_PRICE: float = 1.0

    # Catalog pagination for /products
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100


# Global settings object used across the whole system
settings = Settings()
