import uuid

from sqlalchemy import select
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


def get_user_interactions(db: Session, user_id: str, limit: int) -> list[Interaction]:
    """
    The latest interactions of one user, newest first.
    (CQRS: this is a Query, it only reads)
    A user with no interactions (or unknown) gets an empty list.
    """

    stmt = (
        select(Interaction)
        .where(Interaction.user_id == user_id)
        .order_by(Interaction.created_at.desc())
        .limit(limit)
    )

    return list(db.scalars(stmt).all())


def get_purchased_item_ids(db: Session, user_id: str) -> list[str]:
    """
    Ids of every product this user purchased (each id once).
    Used by /recommendations: never recommend what the user already bought.
    """

    stmt = ( 
        select(Interaction.item_id)
        .where(
            Interaction.user_id == user_id,
            Interaction.event_type == "purchase",
        )
        .distinct()
    )
    return list(db.scalars(stmt))



def get_session_item_ids(db: Session, session_id: uuid.UUID) -> list[str]:
    """
    Ids of every product this session interacted with (any event type, each id once).
    Used by /recommendations: do not show again what the visitor just saw.
    """

    stmt = ( 
        select(Interaction.item_id)
        .where(Interaction.session_id == session_id)
        .distinct()
    )

    return list(db.scalars(stmt))
