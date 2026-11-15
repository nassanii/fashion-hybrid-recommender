URL = "/api/v1/products"
# A real, displayable product (first in popularity order)
EXISTING_ITEM = "B00RLSCLJM"
# Exists in the data but has no image or price, so it must not appear in the store
NOT_DISPLAYABLE_ITEM = "B00201ER88"


# No parameters: returns 200 and the first page with the default values (20 products, starting at 0)
def test_list_products_default_page(client):
    response = client.get(URL)
    data = response.json()
    assert response.status_code == 200
    assert len(data["items"]) == 20
    assert data["limit"] == 20
    assert data["offset"] == 0


# limit sets only the page size, while total is the number of all products in the catalog
def test_list_products_total_is_larger_than_page(client):
    data = client.get(URL, params={"limit": 5}).json()
    assert len(data["items"]) == 5
    assert data["total"] > 5


# The first and second pages share no product, so offset really skips what came before
def test_pagination_pages_do_not_overlap(client):
    page_1 = client.get(URL, params={"limit": 5, "offset": 0}).json()["items"]
    page_2 = client.get(URL, params={"limit": 5, "offset": 5}).json()["items"]
    ids_1 = {item["item_id"] for item in page_1}
    ids_2 = {item["item_id"] for item in page_2}
    # & = intersection: items present in both sets, which must be empty
    assert ids_1 & ids_2 == set()


# An existing, displayable product: returns 200 with the requested id, and its price is not below the minimum
def test_get_existing_product(client):
    response = client.get(f"{URL}/{EXISTING_ITEM}")
    data = response.json()
    assert response.status_code == 200
    assert data["item_id"] == EXISTING_ITEM
    assert data["price"] >= 1.0


# An id that does not exist in the data at all: returns 404
def test_unknown_product_returns_404(client):
    response = client.get(f"{URL}/NOT_A_REAL_ID")
    assert response.status_code == 404


# A product that exists in the data but is not displayable: also returns 404,
# because the store never shows a product without an image or a price
def test_not_displayable_product_returns_404(client):
    response = client.get(f"{URL}/{NOT_DISPLAYABLE_ITEM}")
    assert response.status_code == 404


# limit=0 is below the minimum (1): FastAPI rejects it with 422 before the request reaches our code
def test_limit_zero_is_rejected(client):
    response = client.get(URL, params={"limit": 0})
    assert response.status_code == 422


# limit=101 is above the maximum (100): rejected with 422, so nobody can request the whole catalog at once
def test_limit_above_max_is_rejected(client):
    response = client.get(URL, params={"limit": 101})
    assert response.status_code == 422


# A negative offset makes no sense: rejected with 422
def test_negative_offset_is_rejected(client):
    response = client.get(URL, params={"offset": -1})
    assert response.status_code == 422
