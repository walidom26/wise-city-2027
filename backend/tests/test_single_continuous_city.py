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
        assert token not in main, f"Legacy world call remains: {token}"
    assert '"single_continuous_city"' in world
    assert "ContinuousMetroMainland" in world
    assert "func _create_complete_city" in world


def test_airport_is_an_offshore_island_connected_by_long_sea_bridge():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    assert "EasternAirportIsland" in world
    assert "OpenOcean" in world
    assert "جسر المطار البحري الطويل" in world
    assert '"airport_bridge_approx_length_m": 990.0' in world
    assert '"مدرج مطار وايز الدولي"' in world
    assert "airport_terminal_building.glb" in world
    assert "airport_control_tower.glb" in world
    assert "func _water_surface" in world
    assert "func _airport_bridge_height" in world
    assert "_airport_bridge_guardrail_segments" in world
    assert "_airport_bridge_guardrail_posts" in world


def test_port_is_on_the_opposite_western_coast_and_connected_to_city():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    assert "WesternPortReclaimedCoast" in world
    assert "WesternHarborBasin" in world
    assert '"port_side": "west_opposite_airport"' in world


def test_city_scale_and_neighborhood_grid_are_expanded():
    world = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    assert "WORLD_SIZE := Vector2(9000.0, 8500.0)" in world
    assert "MAINLAND_SIZE := Vector2(7000.0, 8500.0)" in world
    assert "CITY_NEIGHBORHOOD_SPACING := 1250.0" in world
    assert "CITY_NEIGHBORHOOD_COUNT := 5" in world
    assert "WORLD_SIZE" in world
    assert '"world_east_west_span_m": WORLD_SIZE.x' in world
    assert '"world_bounds_area_km2": 76.5' in world
    assert "func get_world_summary" in world
