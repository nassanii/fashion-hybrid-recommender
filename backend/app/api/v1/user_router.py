from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.schemas.interaction_schemas import InteractionReadSchema
from backend.app.services.interaction_service import get_user_interactions

user_router = APIRouter()


@user_router.get(
    "/users/{user_id}/interactions",
    response_model=list[InteractionReadSchema],
    summary="A user's interaction history",
)
def get_user_interactions_endpoint(
    user_id: str,
    limit: int = Query(default=20, ge=1, le=100, description="Number of interactions to return (1-100)"),
    db: Session = Depends(get_db),
):
    return get_user_interactions(db, user_id, limit)
