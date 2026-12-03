"""Ensure every production vehicle manifest entry exists in the gameplay catalogue."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSET_MANIFEST = ROOT / "assets/models/vehicles/vehicle_asset_manifest.json"
CATALOG = ROOT / "data/vehicles_catalog.json"


def test_vehicle_manifest_and_catalog_are_in_sync():
    manifest = json.loads(ASSET_MANIFEST.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    manifest_ids = {item["id"] for item in manifest["vehicles"]}
    catalog_ids = {item["id"] for item in catalog["models"]}
    assert manifest["count"] == len(manifest_ids)
    assert manifest_ids == catalog_ids, {
        "missing_from_catalog": sorted(manifest_ids - catalog_ids),
        "missing_from_manifest": sorted(catalog_ids - manifest_ids),
    }
    classes = {item["id"] for item in catalog["classes"]}
    for vehicle in catalog["models"]:
        assert vehicle["class"] in classes, vehicle["id"]
        assert vehicle["price"] >= 0, vehicle["id"]
        assert vehicle["seats"] >= 1, vehicle["id"]
        assert vehicle["max_speed_mps"] > 0, vehicle["id"]


if __name__ == "__main__":
    test_vehicle_manifest_and_catalog_are_in_sync()
    print("VEHICLE_CATALOG_MANIFEST_SYNC_PASSED")

# CI integration marker: run manifest/catalogue consistency on every relevant change.
