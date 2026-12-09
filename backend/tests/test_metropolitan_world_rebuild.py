from pathlib import Path


def test_legacy_biome_sectors_are_removed_from_world_map():
    source = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    for obsolete in ('"desert": Vector3', '"winter": Vector3', '"mountain_base": Vector3'):
        assert obsolete not in source
    assert "5 x 5 metropolitan street grid" in source
    assert "func _create_metro_neighborhood" in source


def test_world_root_no_longer_generates_legacy_box_district_map():
    source = Path("scripts/main.gd").read_text(encoding="utf-8")
    start = source.index("func _build_city() -> void:")
    end = source.index("\nfunc _streetlight", start)
    city_builder = source[start:end]
    assert "build_world" in city_builder
    assert 'Vector3(560, 0.8, 560)' not in city_builder
    assert "_build_outer_districts()" not in city_builder
