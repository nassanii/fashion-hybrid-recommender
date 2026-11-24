URL = "/api/v1/recommendations"
# A user the CF model knows (has purchase history)
KNOWN_USER = "A2RYJBGBV98W7P"
# A real product used as the item being viewed
CURRENT_ITEM = "B00RLSCLJM"
# Same title as CURRENT_ITEM under a different id (a duplicate listing fixed in T-05)
DUPLICATE_OF_CURRENT = "B00G8Q7JZ4"
# A second real product, unlike CURRENT_ITEM (T-31)
OTHER_CURRENT_ITEM = "B000P0X15G"


# No user and no item: the cold start scenario, returning exactly top_k results
def test_cold_start_returns_top_k_results(client):
    response = client.get(URL, params={"top_k": 10})
    assert response.status_code == 200
    data = response.json()
    assert len(data["results"]) == 10
    assert data["metadata"]["scenario"] == "Pure Cold Start (Global Popularity)"


# The maximum top_k still returns a full list, so the candidate pool is large enough after the business rules
def test_top_k_50_returns_50_results(client):
    response = client.get(URL, params={"top_k": 50})
    assert len(response.json()["results"]) == 50


# A known user without a current item gets the home feed scenario
def test_known_user_gets_home_feed_scenario(client):
    response = client.get(URL, params={"user_id": KNOWN_USER})
    assert response.json()["metadata"]["scenario"] == "Registered User (Home Feed)"


# An unknown user does not cause an error: the API falls back to cold start
def test_unknown_user_falls_back_to_cold_start(client):
    response = client.get(URL, params={"user_id": "NOT_A_REAL_USER"})
    assert response.status_code == 200
    assert response.json()["metadata"]["scenario"] == "Pure Cold Start (Global Popularity)"


# top_k=0 is below the minimum (1): FastAPI rejects it with 422
def test_top_k_zero_is_rejected(client):
    response = client.get(URL, params={"top_k": 0})
    assert response.status_code == 422


# top_k=51 is above the maximum (50): rejected with 422
def test_top_k_above_limit_is_rejected(client):
    response = client.get(URL, params={"top_k": 51})
    assert response.status_code == 422


# The same product never appears twice in one list (a set drops duplicates, so the lengths must match)
def test_results_have_no_duplicate_items(client):
    response = client.get(URL, params={"user_id": KNOWN_USER, "current_item_id": CURRENT_ITEM, "top_k": 50})
    item_ids = [item["item_id"] for item in response.json()["results"]]
    assert len(item_ids) == len(set(item_ids))


# The product being viewed is never recommended to itself
def test_current_item_is_not_recommended(client):
    response = client.get(URL, params={"current_item_id": CURRENT_ITEM, "top_k": 50})
    item_ids = [item["item_id"] for item in response.json()["results"]]
    assert CURRENT_ITEM not in item_ids


# Regression test for the T-05 fix: a duplicate of the current item (same title, different id) is not recommended either
def test_duplicate_of_current_item_is_not_recommended(client):
    response = client.get(URL, params={"current_item_id": CURRENT_ITEM, "top_k": 50})
    item_ids = [item["item_id"] for item in response.json()["results"]]
    assert DUPLICATE_OF_CURRENT not in item_ids


# T-31 (B-17): on a product page, a known user first sees items similar to the current one
def test_known_user_on_product_page_gets_similar_slots_first(client):
    response = client.get(URL, params={"user_id": KNOWN_USER, "current_item_id": CURRENT_ITEM, "top_k": 10})
    assert response.status_code == 200
    sections = [item["section"] for item in response.json()["results"]]
    assert sections[:5] == ["similar"] * 5
    assert set(sections[5:]) == {"for_you"}


# T-31 (B-17): the current item drives the picks, so two items give different similar slots
def test_current_item_changes_the_similar_slots(client):
    def similar_ids(item_id):
        response = client.get(URL, params={"user_id": KNOWN_USER, "current_item_id": item_id, "top_k": 10})
        return {item["item_id"] for item in response.json()["results"] if item["section"] == "similar"}

    assert similar_ids(CURRENT_ITEM).isdisjoint(similar_ids(OTHER_CURRENT_ITEM))


# Other scenarios keep a single "for you" list
def test_home_feed_has_only_for_you_section(client):
    response = client.get(URL, params={"user_id": KNOWN_USER, "top_k": 10})
    assert {item["section"] for item in response.json()["results"]} == {"for_you"}
