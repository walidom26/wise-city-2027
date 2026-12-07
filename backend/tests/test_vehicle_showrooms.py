"""Regression checks for the five public vehicle dealership categories."""

from fastapi.testclient import TestClient

from app.main import app, VEHICLE_CATALOG

client = TestClient(app)


def test_showrooms_keep_sports_and_legendary_separate():
    response = client.get("/vehicles/showrooms")
    assert response.status_code == 200, response.text

    showrooms = {row["id"]: row["vehicles"] for row in response.json()}
    assert set(showrooms) == {"standard", "luxury", "sports", "motorcycles", "legendary"}

    expected = {
        "standard": {
            key for key, value in VEHICLE_CATALOG.items()
            if value["price"] > 0 and not value.get("faction")
            and value["category"] not in {"luxury", "sports", "motorcycle", "legendary"}
        },
        "luxury": {
            key for key, value in VEHICLE_CATALOG.items()
            if value["price"] > 0 and not value.get("faction") and value["category"] == "luxury"
        },
        "sports": {
            key for key, value in VEHICLE_CATALOG.items()
            if value["price"] > 0 and not value.get("faction") and value["category"] == "sports"
        },
        "motorcycles": {
            key for key, value in VEHICLE_CATALOG.items()
            if value["price"] > 0 and not value.get("faction") and value["category"] == "motorcycle"
        },
        "legendary": {
            key for key, value in VEHICLE_CATALOG.items()
            if value["price"] > 0 and not value.get("faction") and value["category"] == "legendary"
        },
    }

    actual = {
        showroom_id: {vehicle["id"] for vehicle in vehicles}
        for showroom_id, vehicles in showrooms.items()
    }
    assert actual == expected
    all_ids = [vehicle_id for group in actual.values() for vehicle_id in group]
    assert len(all_ids) == len(set(all_ids)), "A vehicle must belong to exactly one showroom"
    assert "hypercar" in actual["legendary"]
    assert "sport_coupe" in actual["sports"]
    assert not (actual["standard"] & (actual["sports"] | actual["legendary"]))
