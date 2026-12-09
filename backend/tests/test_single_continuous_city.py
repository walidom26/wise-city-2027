from pathlib import Path


def test_world_is_one_continuous_city_without_sector_streaming():
    source = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    forbidden = ("SECTOR_CENTERS", "_sector_roots", "_build_sector", "_unload_sector",
                 "_update_loaded_sectors", "get_streaming_summary", "streamed sectors")
    for token in forbidden:
        assert token not in source, f"Legacy sector system remains: {token}"
    assert '"single_continuous_city"' in source
    assert "func _create_complete_city" in source
    assert "func _create_city_neighborhood" in source


def test_complete_city_generates_all_neighborhoods_in_one_build_pass():
    source = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    build = source[source.index("func build_world() -> void:"):source.index("func _create_complete_city")]
    assert "_create_complete_city()" in build
    assert "_update_loaded_sectors" not in build
    assert "CITY_NEIGHBORHOOD_COUNT * CITY_NEIGHBORHOOD_COUNT" in build
