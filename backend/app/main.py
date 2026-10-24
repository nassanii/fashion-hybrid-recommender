from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from backend.app.api.v1.recommendation_router import recommendation_router
from backend.app.core.config import settings
from backend.app.services.recommender_service import RecommenderService


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: runs once, before the server accepts any request
    app.state.recommender_service = RecommenderService()
    yield
    # Shutdown: nothing to clean up yet


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)

app.include_router(recommendation_router, prefix=settings.API_V1_STR)


@app.get("/health")
def health(request: Request):
    return {
        "status": "ok",
        "models_ready": request.app.state.recommender_service.is_ready,
    }
