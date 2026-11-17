from pydantic import BaseModel


class SampleUserSchema(BaseModel):
    """
    A demo user the CF model knows, for the store's user picker
    """

    user_id: str
    # Purchases/reviews this user has in the training data
    interactions_count: int
