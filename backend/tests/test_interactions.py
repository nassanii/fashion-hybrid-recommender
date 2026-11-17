import uuid

from sqlalchemy import select

from backend.app.models import User

INTERACTIONS_URL = "/api/v1/interactions"
RECOMMENDATIONS_URL = "/api/v1/recommendations"
# A user the CF model knows well (first in /users/sample)
KNOWN_USER = "A3G5KDMFNRUXHB"
# A real product id; the test database starts empty, so each test adds the products it needs
ITEM = "B00RLSCLJM"
OTHER_ITEM = "B00G8Q7JZ4"


def history_url(user_id: str) -> str:
    return f"/api/v1/users/{user_id}/interactions"


def post_interaction(client, item_id: str, event_type: str, user_id: str | None = None, session_id: uuid.UUID | None = None):
    payload = {
        "user_id": user_id,
        "session_id": str(session_id or uuid.uuid4()),
        "item_id": item_id,
        "event_type": event_type,
    }
    return client.post(INTERACTIONS_URL, json=payload)


def recommended_ids(client, **params) -> list[str]:
    response = client.get(RECOMMENDATIONS_URL, params=params)
    assert response.status_code == 200
    return [item["item_id"] for item in response.json()["results"]]


# ---------- POST /interactions ----------

# A valid interaction is saved: 201, and PostgreSQL filled in id and created_at
def test_valid_interaction_is_saved(client, add_product):
    add_product(ITEM)
    session_id = uuid.uuid4()

    response = post_interaction(client, ITEM, "view", user_id="test_user", session_id=session_id)

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["created_at"] is not None
    assert data["user_id"] == "test_user"
    assert data["session_id"] == str(session_id)
    assert data["item_id"] == ITEM
    assert data["event_type"] == "view"


# An anonymous visitor (no user_id) can still be recorded
def test_anonymous_interaction_is_saved(client, add_product):
    add_product(ITEM)
    response = post_interaction(client, ITEM, "add_to_cart")
    assert response.status_code == 201
    assert response.json()["user_id"] is None


# An event_type outside view/add_to_cart/purchase is rejected by Pydantic before reaching the database
def test_bad_event_type_is_rejected(client, add_product):
    add_product(ITEM)
    response = post_interaction(client, ITEM, "like", user_id="test_user")
    assert response.status_code == 422


# A product that is not in store.products returns 404, not a 500 from the foreign key
def test_unknown_product_returns_404(client, db):
    response = post_interaction(client, "XXXXXXXXXX", "view", user_id="test_user")
    assert response.status_code == 404


# A user_id never seen before is created in store.users together with the interaction
def test_new_user_is_created(client, db, add_product):
    add_product(ITEM)
    assert db.get(User, "brand_new_user") is None

    response = post_interaction(client, ITEM, "view", user_id="brand_new_user")

    assert response.status_code == 201
    assert db.scalar(select(User).where(User.user_id == "brand_new_user")) is not None


# ---------- GET /users/{user_id}/interactions ----------

# History comes back newest first
def test_history_is_newest_first(client, add_product):
    add_product(ITEM)
    for event_type in ["view", "add_to_cart", "purchase"]:
        post_interaction(client, ITEM, event_type, user_id="test_user")

    response = client.get(history_url("test_user"))

    assert response.status_code == 200
    assert [row["event_type"] for row in response.json()] == ["purchase", "add_to_cart", "view"]


# limit caps the number of rows, keeping the newest ones
def test_history_limit(client, add_product):
    add_product(ITEM)
    for event_type in ["view", "add_to_cart", "purchase"]:
        post_interaction(client, ITEM, event_type, user_id="test_user")

    response = client.get(history_url("test_user"), params={"limit": 2})

    assert [row["event_type"] for row in response.json()] == ["purchase", "add_to_cart"]


# History only contains the requested user's interactions
def test_history_only_has_that_user(client, add_product):
    add_product(ITEM)
    post_interaction(client, ITEM, "view", user_id="user_a")
    post_interaction(client, ITEM, "view", user_id="user_b")

    response = client.get(history_url("user_a"))

    assert [row["user_id"] for row in response.json()] == ["user_a"]


# An unknown user is not an error: just an empty history
def test_unknown_user_has_empty_history(client, db):
    response = client.get(history_url("nobody"))
    assert response.status_code == 200
    assert response.json() == []


# ---------- /recommendations reads the interactions ----------

# After a purchase, that product is never recommended to the same user again
def test_purchased_item_is_not_recommended(client, add_product):
    first_item = recommended_ids(client, user_id=KNOWN_USER)[0]
    add_product(first_item)

    post_interaction(client, first_item, "purchase", user_id=KNOWN_USER)

    assert first_item not in recommended_ids(client, user_id=KNOWN_USER)


# Only a purchase excludes: a product the user merely viewed (in another session) can still be recommended
def test_viewed_item_is_still_recommended(client, add_product):
    first_item = recommended_ids(client, user_id=KNOWN_USER)[0]
    add_product(first_item)

    post_interaction(client, first_item, "view", user_id=KNOWN_USER)

    assert first_item in recommended_ids(client, user_id=KNOWN_USER)


# A product seen in the current session is not shown again in that session, but other sessions still get it
def test_session_item_is_not_recommended_in_that_session(client, add_product):
    first_item = recommended_ids(client)[0]
    add_product(first_item)
    session_id = uuid.uuid4()

    post_interaction(client, first_item, "view", session_id=session_id)

    assert first_item not in recommended_ids(client, session_id=str(session_id))
    assert first_item in recommended_ids(client, session_id=str(uuid.uuid4()))
