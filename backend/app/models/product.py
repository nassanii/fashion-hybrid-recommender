from decimal import Decimal

from sqlalchemy import Boolean, Numeric, String, Text, false
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.database import Base


class Product(Base):
    """
    store.products: copy of products.parquet, so interactions can reference real products (FK).
    """

    __tablename__ = "products"
    __table_args__ = {"schema": "store"}

    item_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    title: Mapped[str | None] = mapped_column(Text)
    brand: Mapped[str] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    price_is_estimated: Mapped[bool] = mapped_column(Boolean, server_default=false())
    image_url: Mapped[str | None] = mapped_column(Text)
