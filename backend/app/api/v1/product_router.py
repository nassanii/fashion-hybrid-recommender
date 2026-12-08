from fastapi import APIRouter, HTTPException, Query, Request

from backend.app.core.config import settings
from backend.app.core.rate_limit import API_RATE_LIMIT, limiter
from backend.app.schemas.product_schemas import ProductListResponseSchema, ProductSchema

product_router = APIRouter()

CATALOG_NOT_READY = "Product catalog is not loaded yet. Try again shortly."


@product_router.get("/products", response_model=ProductListResponseSchema, summary="List products")
@limiter.limit(API_RATE_LIMIT)
def list_products_endpoint(
    request: Request,
    limit: int = Query(
        default=settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description=f"Number of products per page (1-{settings.MAX_PAGE_SIZE})",
    ),
    offset: int = Query(
        default=0,
        ge=0,
        description="Number of products to skip from the start (0 = first page)",
    ),
):
    catalog_service = getattr(request.app.state, "catalog_service", None)
    if catalog_service is None or not catalog_service.is_ready:
        raise HTTPException(status_code=503, detail=CATALOG_NOT_READY)

    items, total = catalog_service.get_products_page(limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@product_router.get("/products/{item_id}", response_model=ProductSchema, summary="Get product details")
@limiter.limit(API_RATE_LIMIT)
def get_product_endpoint(request: Request, item_id: str):
    catalog_service = getattr(request.app.state, "catalog_service", None)
    if catalog_service is None or not catalog_service.is_ready:
        raise HTTPException(status_code=503, detail=CATALOG_NOT_READY)

    product = catalog_service.get_product(item_id=item_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product '{item_id}' not found")
    return product
