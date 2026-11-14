import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware 

from backend.app.api.v1.product_router import product_router
from backend.app.api.v1.recommendation_router import recommendation_router
from backend.app.core.config import settings
from backend.app.services.catalog_service import CatalogService
from backend.app.services.recommender_service import RecommenderService
from backend.app.services.retrieval_service import RetrievalService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # الإقلاع: يعمل مرة واحدة، قبل أن يستقبل السيرفر أي طلب
    # Startup: runs once, before the server accepts any request
    catalog_service = CatalogService()
    retrieval_service = RetrievalService()
    app.state.catalog_service = catalog_service
    app.state.recommender_service = RecommenderService(catalog_service, retrieval_service)
    yield
    # الإغلاق: لا يوجد شيء نحتاج تنظيفه حالياً
    # Shutdown: nothing to clean up yet


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware , 
    allow_origins=settings.CORS_ORIGINS ,
    allow_methods=["GET" , "POST"] ,
    allow_headers=["*"],
)


app.include_router(recommendation_router, prefix=settings.API_V1_STR)
app.include_router(product_router, prefix=settings.API_V1_STR)


@app.get("/health")
def health(request: Request):
    return {
        "status": "ok",
        "models_ready": request.app.state.recommender_service.is_ready,
    }
