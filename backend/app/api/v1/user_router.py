from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from backend.app.core.rate_limit import API_RATE_LIMIT, limiter
from backend.app.db.database import get_db
from backend.app.schemas.interaction_schemas import InteractionReadSchema
from backend.app.schemas.user_schemas import SampleUserSchema
from backend.app.services.interaction_service import get_user_interactions

user_router = APIRouter()


@user_router.get(
    "/users/{user_id}/interactions",
    response_model=list[InteractionReadSchema],
    summary="A user's interaction history",
)
@limiter.limit(API_RATE_LIMIT)
def get_user_interactions_endpoint(
    request: Request,
    user_id: str,
    limit: int = Query(default=20, ge=1, le=100, description="Number of interactions to return (1-100)"),
    db: Session = Depends(get_db),
):
    return get_user_interactions(db, user_id, limit)


@user_router.get(
    "/users/sample",
    response_model=list[SampleUserSchema],
    summary="Demo users known to the recommendation model",
)
@limiter.limit(API_RATE_LIMIT)
def get_sample_users_endpoint(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100, description="Number of users to return (1-100)"),
):
    retrieval_service = getattr(request.app.state, "retrieval_service", None)
    if retrieval_service is None or not retrieval_service.is_ready:
        raise HTTPException(status_code=503, detail="Recommendation models are not loaded yet. Try again shortly.")

    users = retrieval_service.sample_users(limit)
    return [{"user_id": user_id, "interactions_count": count} for user_id, count in users]
