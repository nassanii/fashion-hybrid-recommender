# Unit tests: they call rank_candidates directly with tiny hand-made data,
# so they need no client, no models and no server (fast, and they test one rule only)
from backend.app.services.recommender_service import rank_candidates


# A higher final_score comes first
def test_higher_score_comes_first():
    candidates = [
        {"item_id": "A", "final_score": 0.2},
        {"item_id": "B", "final_score": 0.9},
    ]
    ranked = rank_candidates(candidates)
    assert ranked[0]["item_id"] == "B"


# Equal scores are ordered by item_id, whatever order they came in
def test_equal_scores_are_ordered_by_item_id():
    # Same score, and "B" comes before "A" in the input on purpose
    candidates = [
        {"item_id": "B", "final_score": 0.5},
        {"item_id": "A", "final_score": 0.5},
    ]
    ranked = rank_candidates(candidates)
    assert [c["item_id"] for c in ranked] == ["A", "B"]
