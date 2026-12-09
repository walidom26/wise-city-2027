from pathlib import Path


def test_world_is_one_continuous_city_without_sector_streaming():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    main = Path("scripts/main.gd").read_text(encoding="utf-8")
    forbidden = ("SECTOR_CENTERS", "_sector_roots", "_build_sector", "_unload_sector",
                 "_update_loaded_sectors", "get_streaming_summary", "set_stream_focus")
    for token in forbidden:
        assert token not in world, f"Legacy sector system remains in world script: {token}"
        assert token not in main, f"Legacy sector call remains in game root: {token}"
    assert '"single_continuous_city"' in world
    assert "ContinuousMetroLand" in world
    assert "func _create_complete_city" in world


def test_all_city_neighborhoods_are_built_under_one_world_root():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    build = world[world.index("func build_world() -> void:"):world.index("func _create_complete_city")]
    assert "_create_complete_city()" in build
    assert "CITY_NEIGHBORHOOD_COUNT * CITY_NEIGHBORHOOD_COUNT" in build
    assert "func get_world_summary" in world
