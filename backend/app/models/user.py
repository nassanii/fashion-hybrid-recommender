from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.database import Base


class User(Base):
    """
    store.users: a person who used our store. Created on their first interaction.
    """

    __tablename__ = "users"
    __table_args__ = {"schema": "store"}

    # Amazon user id, the same key the CF model uses
    user_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    # First visit; set by PostgreSQL itself (UTC)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
