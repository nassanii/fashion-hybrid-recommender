from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from backend.app.core.config import settings
from backend.app.services.recommender import RecommenderService
from backend.app.api.v1.recommendations import router as recommendations_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: runs once, before the server accepts any request
    app.state.recommender = RecommenderService()
    yield
    # Shutdown: nothing to clean up yet


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)

app.include_router(recommendations_router, prefix=settings.API_V1_STR)

@app.get("/health")
def health(request: Request):
    return {
        "status": "ok",
        "models_ready": request.app.state.recommender.is_ready,
    }

