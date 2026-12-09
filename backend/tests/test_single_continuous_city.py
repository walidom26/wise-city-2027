from pathlib import Path


def test_world_is_one_continuous_city_without_sectors_or_island_biomes():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    main = Path("scripts/main.gd").read_text(encoding="utf-8")
    forbidden = (
        "SECTOR_CENTERS", "_sector_roots", "_build_sector", "_unload_sector",
        "_update_loaded_sectors", "get_streaming_summary", "set_stream_focus",
        "_create_winter_city", "_create_desert_race_hub", "_create_mountain_base",
        "NorthWinterLand", "SouthDesertLand", "WinterPlaza",
    )
    for token in forbidden:
        assert token not in world, f"Legacy map architecture remains: {token}"
        assert token not in main, f"Legacy world call remains in game root: {token}"
    assert '"single_continuous_city"' in world
    assert "ContinuousMetroLand" in world
    assert "func _create_complete_city" in world


def test_all_city_neighborhoods_are_built_in_one_pass():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    build = world[world.index("func build_world() -> void:"):world.index("func _create_complete_city")]
    assert "_create_complete_city()" in build
    assert "CITY_NEIGHBORHOOD_COUNT * CITY_NEIGHBORHOOD_COUNT" in build
    assert "func get_world_summary" in world
