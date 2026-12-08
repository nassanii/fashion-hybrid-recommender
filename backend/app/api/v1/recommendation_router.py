import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.rate_limit import API_RATE_LIMIT, limiter
from backend.app.db.database import get_db
from backend.app.schemas.recommendation_schemas import RecommendationResponseSchema
from backend.app.services.interaction_service import get_purchased_item_ids, get_session_item_ids

recommendation_router = APIRouter()

RECOMMENDATIONS_DESCRIPTION = """
Returns personalized product recommendations from the hybrid funnel
(collaborative filtering + content-based + popularity).

The scenario, and the weight of each model, depends on what you send:

- **No parameters:** global popularity (new visitor).
- **`user_id` only:** home feed based on the user's history.
- **`current_item_id` only:** items similar to the product being viewed (anonymous visitor).
- **Both:** the user's taste combined with similarity to the current product.

An unknown `user_id` is treated as a new visitor, not as an error.

Never recommended: products the user already **purchased**, and products already seen
in the current **`session_id`** (both read from the interactions database).
The chosen scenario and weights are returned in `metadata`.
"""


@recommendation_router.get(
    "/recommendations",
    response_model=RecommendationResponseSchema,
    summary="Get recommendations",
    description=RECOMMENDATIONS_DESCRIPTION,
)
@limiter.limit(API_RATE_LIMIT)
def get_recommendations_endpoint(
    request: Request,
    user_id: str | None = None,
    current_item_id: str | None = None,
    session_id: uuid.UUID | None = Query(default=None, description="Browser session: its products are not recommended again"),
    top_k: int = Query(
        default=settings.DEFAULT_TOP_K,
        ge=1,
        le=settings.MAX_TOP_K,
        description=f"Number of recommendations to return (1-{settings.MAX_TOP_K})",
    ),
    db: Session = Depends(get_db),
):
    recommender_service = getattr(request.app.state, "recommender_service", None)
    if recommender_service is None or not recommender_service.is_ready:
        raise HTTPException(
            status_code=503,
            detail="Recommendation models are not loaded yet. Try again shortly.",
        )

    # Real-time filtering from the interactions history (the models themselves learn offline)
    purchased_item_ids = get_purchased_item_ids(db, user_id) if user_id else []
    session_item_ids = get_session_item_ids(db, session_id) if session_id else []

    results, metadata = recommender_service.get_recommendations(
        user_id=user_id,
        current_item_id=current_item_id,
        top_k=top_k,
        session_exclude_ids=session_item_ids,
        purchased_item_ids=purchased_item_ids,
    )
    return {"results": results, "metadata": metadata}
