# Import every model here, so Base.metadata knows all tables before they are created
from backend.app.models.interaction import Interaction
from backend.app.models.product import Product
from backend.app.models.user import User

__all__ = ["Interaction", "Product", "User"]
