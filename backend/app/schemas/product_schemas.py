from pydantic import BaseModel


class ProductSchema(BaseModel):
    item_id: str
    title: str
    brand: str
    price: float
    # True: سعر مولّد (90% من البيانات بلا سعر حقيقي)
    # True: generated price (90% of the source data has no real price)
    price_is_estimated: bool
    image_url: str


class ProductListResponseSchema(BaseModel):
    items: list[ProductSchema]
    total: int
    limit: int
    offset: int
