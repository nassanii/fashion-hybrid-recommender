from pydantic import BaseModel


class ProductSchema(BaseModel):
    item_id: str
    title: str
    brand: str
    price: float
    image_url: str


class ProductListResponseSchema(BaseModel):
    items: list[ProductSchema]
    total: int
    limit: int
    offset: int
