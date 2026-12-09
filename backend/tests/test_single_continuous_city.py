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
    assert "ContinuousMetroMainland" in world
    assert "func _create_complete_city" in world


def test_airport_is_an_offshore_island_connected_by_long_sea_bridge():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    assert "EasternAirportIsland" in world
    assert "OpenOcean" in world
    assert "جسر المطار البحري الطويل" in world
    assert '"airport_bridge_approx_length_m": 1040.0' in world
    assert '"مدرج مطار وايز الدولي"' in world
    assert "airport_terminal_building.glb" in world
    assert "airport_control_tower.glb" in world
    assert "func _water_surface" in world


def test_port_is_on_the_opposite_western_coast_and_connected_to_city():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    assert "WesternPortReclaimedCoast" in world
    assert "طريق الوصول الغربي إلى الميناء" in world
    assert '"port_side": "west_opposite_airport"' in world
    assert "industrial_factory_building.glb" in world
    assert "industrial_metal_warehouse.glb" in world


def test_city_scale_and_neighborhood_grid_are_expanded():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    assert "MAINLAND_SIZE := Vector2(2600.0, 2600.0)" in world
    assert "CITY_NEIGHBORHOOD_SPACING := 400.0" in world
    assert "CITY_NEIGHBORHOOD_COUNT := 5" in world
    assert "Vector2(7000, 6200)" in world
    assert "func get_world_summary" in world
