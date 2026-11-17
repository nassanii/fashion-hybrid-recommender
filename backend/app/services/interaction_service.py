from sqlalchemy.orm import Session

from backend.app.models import Interaction, Product, User
from backend.app.schemas.interaction_schemas import InteractionCreateSchema


class ProductNotFoundError(Exception):
    """
    The interaction refers to a product that is not in store.products
    """


def create_interaction(db: Session, payload: InteractionCreateSchema) -> Interaction:
    """
    Save one interaction and return it, with id and created_at filled in by PostgreSQL.
    (CQRS: this is a Command, it changes data)

    Steps:
    1. The product must exist, otherwise raise ProductNotFoundError
    2. If a user_id was sent and that user is not in store.users yet, create the user
    3. Add the new Interaction to the session
    4. Commit (only now is anything sent to PostgreSQL)
    5. Refresh the object, so it holds the id and created_at PostgreSQL generated
    6. Return it
    """
    product = db.get(Product, payload.item_id)
    if product is None:
        raise ProductNotFoundError()

    if payload.user_id is not None:
        user = db.get(User, payload.user_id)
        if user is None:
            db.add(User(user_id=payload.user_id))
            db.flush()

    interaction = Interaction(
        user_id=payload.user_id,
        session_id=payload.session_id,
        item_id=payload.item_id,
        event_type=payload.event_type,
    )

    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction