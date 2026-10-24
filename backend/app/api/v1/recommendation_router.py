from fastapi import APIRouter, Request

from backend.app.schemas.recommendation_schemas import RecommendationResponseSchema

recommendation_router = APIRouter()


@recommendation_router.get("/recommendations", response_model=RecommendationResponseSchema)
def get_recommendations_endpoint(
    request: Request,
    user_id: str | None = None,
    current_item_id: str | None = None,
    top_k: int = 10,
):
    recommender_service = request.app.state.recommender_service
    results, metadata = recommender_service.get_recommendations(
        user_id=user_id,
        current_item_id=current_item_id,
        top_k=top_k,
    )
    return {"results": results, "metadata": metadata}
