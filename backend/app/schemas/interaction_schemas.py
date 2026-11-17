import uuid
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class EventType(StrEnum):
    """
    The only interaction types the API accepts (same values as the database CHECK constraint)
    """

    VIEW = "view"
    ADD_TO_CART = "add_to_cart"
    PURCHASE = "purchase"


class InteractionCreateSchema(BaseModel):
    """
    What the client sends. No id and no created_at: PostgreSQL sets them.
    """

    # None = anonymous visitor
    user_id: str | None = Field(default=None, max_length=20)
    session_id: uuid.UUID
    item_id: str = Field(min_length=10, max_length=10)
    event_type: EventType


class InteractionReadSchema(BaseModel):
    """
    What the API returns: the saved row, including the values PostgreSQL generated
    """

    # Read the fields from a SQLAlchemy object (interaction.id) instead of a dict
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: str | None
    session_id: uuid.UUID
    item_id: str
    event_type: EventType
    created_at: datetime
