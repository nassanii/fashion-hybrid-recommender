from fastapi import APIRouter, HTTPException, Query, Request

from backend.app.core.config import settings
from backend.app.schemas.recommendation_schemas import RecommendationResponseSchema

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
The chosen scenario and weights are returned in `metadata`.
"""


@recommendation_router.get(
    "/recommendations",
    response_model=RecommendationResponseSchema,
    summary="Get recommendations",
    description=RECOMMENDATIONS_DESCRIPTION,
)
def get_recommendations_endpoint(
    request: Request,
    user_id: str | None = None,
    current_item_id: str | None = None,
    top_k: int = Query(
        default=settings.DEFAULT_TOP_K,
        ge=1,
        le=settings.MAX_TOP_K,
        description=f"Number of recommendations to return (1-{settings.MAX_TOP_K})",
    ),
):
    recommender_service = getattr(request.app.state, "recommender_service", None)
    if recommender_service is None or not recommender_service.is_ready:
        raise HTTPException(
            status_code=503,
            detail="Recommendation models are not loaded yet. Try again shortly.",
        )

    results, metadata = recommender_service.get_recommendations(
        user_id=user_id,
        current_item_id=current_item_id,
        top_k=top_k,
    )
    return {"results": results, "metadata": metadata}
