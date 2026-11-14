URL = "/api/v1/recommendations"
KNOWN_USER = "A2RYJBGBV98W7P"
CURRENT_ITEM = "B00RLSCLJM"
DUPLICATE_OF_CURRENT = "B00G8Q7JZ4"



def test_cold_start_returns_top_k_results(client):
    response = client.get(URL, params={"top_k": 10})
    assert response.status_code == 200
    data = response.json()
    assert len(data["results"]) == 10
    assert data["metadata"]["scenario"] == "Pure Cold Start (Global Popularity)"



def test_top_k_50_returns_50_results(client):
    response = client.get(URL, params={"top_k": 50})
    assert len(response.json()["results"]) == 50



def test_known_user_gets_home_feed_scenario(client):
    response = client.get(URL, params={"user_id": KNOWN_USER})
    assert response.json()["metadata"]["scenario"] == "Registered User (Home Feed)"



def test_unknown_user_falls_back_to_cold_start(client):
    response = client.get(URL, params={"user_id": "NOT_A_REAL_USER"})
    assert response.status_code == 200
    assert response.json()["metadata"]["scenario"] == "Pure Cold Start (Global Popularity)"


def test_top_k_zero_is_rejected(client):
    response = client.get(URL, params={"top_k": 0})
    assert response.status_code == 422


def test_top_k_above_limit_is_rejected(client):
    response = client.get(URL, params={"top_k": 51})
    assert response.status_code == 422



def test_results_have_no_duplicate_items(client):
    response = client.get(URL, params={"user_id": KNOWN_USER, "current_item_id": CURRENT_ITEM, "top_k": 50})
    item_ids = [item["item_id"] for item in response.json()["results"]]
    assert len(item_ids) == len(set(item_ids))




def test_current_item_is_not_recommended(client):
    response = client.get(URL, params={"current_item_id": CURRENT_ITEM, "top_k": 50})
    item_ids = [item["item_id"] for item in response.json()["results"]]
    assert CURRENT_ITEM not in item_ids





def test_duplicate_of_current_item_is_not_recommended(client):
    response = client.get(URL, params={"current_item_id": CURRENT_ITEM, "top_k": 50})
    item_ids = [item["item_id"] for item in response.json()["results"]]
    assert DUPLICATE_OF_CURRENT not in item_ids