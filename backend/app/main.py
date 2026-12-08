import logging



from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from backend.app.core.rate_limit import limiter


from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1.interaction_router import interaction_router
from backend.app.api.v1.product_router import product_router
from backend.app.api.v1.recommendation_router import recommendation_router
from backend.app.api.v1.user_router import user_router
from backend.app.core.config import settings
from backend.app.db.database import init_db
from backend.app.services.catalog_service import CatalogService
from backend.app.services.recommender_service import RecommenderService
from backend.app.services.retrieval_service import RetrievalService

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: runs once, before the server accepts any request
    # Create the database schemas and tables if they are missing (PostgreSQL must be running)
    init_db()
    catalog_service = CatalogService()
    retrieval_service = RetrievalService()
    app.state.catalog_service = catalog_service
    app.state.retrieval_service = retrieval_service
    app.state.recommender_service = RecommenderService(catalog_service, retrieval_service)
    yield
    # Shutdown: nothing to clean up yet


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)


# Rate limiting: each endpoint has @limiter.limit; a blocked request gets 429
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


app.include_router(recommendation_router, prefix=settings.API_V1_STR)
app.include_router(product_router, prefix=settings.API_V1_STR)
app.include_router(interaction_router, prefix=settings.API_V1_STR)
app.include_router(user_router, prefix=settings.API_V1_STR)


@app.get("/health")
def health(request: Request):
    # getattr with a default: if the service was never created, report "not ready" instead of crashing with 500
    recommender_service = getattr(request.app.state, "recommender_service", None)
    return {
        "status": "ok",
        "models_ready": recommender_service is not None and recommender_service.is_ready,
    }
