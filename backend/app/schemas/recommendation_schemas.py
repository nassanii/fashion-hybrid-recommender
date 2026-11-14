from pydantic import BaseModel


class RecommendedItemSchema(BaseModel):
    item_id: str
    title: str
    brand: str
    price: float
    # True: سعر مولّد (90% من البيانات بلا سعر حقيقي)
    # True: generated price (90% of the source data has no real price)
    price_is_estimated: bool
    image_url: str
    hybrid_score: float
    cf_score: float
    cb_score: float
    pop_score: float


class RecommendationMetadataSchema(BaseModel):
    scenario: str
    weights: dict[str, float]
    candidates_evaluated: int
    latency_ms: float


class RecommendationResponseSchema(BaseModel):
    results: list[RecommendedItemSchema]
    metadata: RecommendationMetadataSchema
