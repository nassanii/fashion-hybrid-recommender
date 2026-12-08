from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.core.rate_limit import API_RATE_LIMIT, limiter
from backend.app.db.database import get_db
from backend.app.schemas.interaction_schemas import InteractionCreateSchema, InteractionReadSchema
from backend.app.services.interaction_service import ProductNotFoundError, create_interaction

interaction_router = APIRouter()


@interaction_router.post(
    "/interactions",
    response_model=InteractionReadSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Record an interaction",
)
@limiter.limit(API_RATE_LIMIT)
def create_interaction_endpoint(
    request: Request, payload: InteractionCreateSchema, db: Session = Depends(get_db)
):
    try:
        return create_interaction(db, payload)
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail=f"Product '{payload.item_id}' not found")
