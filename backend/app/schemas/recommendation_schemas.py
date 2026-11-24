from typing import Literal

from pydantic import BaseModel

from backend.app.schemas.product_schemas import ProductSchema


# Inherits every product field (item_id, title, brand, price, price_is_estimated, image_url)
# and adds only the recommendation scores
class RecommendedItemSchema(ProductSchema):
    hybrid_score: float
    cf_score: float
    cb_score: float
    pop_score: float
    # "similar": anchored on the current item; "for_you": the shopper's taste (T-31)
    section: Literal["similar", "for_you"] = "for_you"


class RecommendationMetadataSchema(BaseModel):
    scenario: str
    weights: dict[str, float]
    candidates_evaluated: int
    latency_ms: float


class RecommendationResponseSchema(BaseModel):
    results: list[RecommendedItemSchema]
    metadata: RecommendationMetadataSchema
