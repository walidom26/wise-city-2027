from pathlib import Path


def test_city_masterplan_connects_all_major_district_corridors():
    source = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    required_corridors = (
        "محور المحيط الغربي — الميناء إلى وسط المدينة",
        "محور وسط المدينة — الحي القديم",
        "محور وسط المدينة — الحي الراقي",
        "محور الشمال الحضري",
        "محور الجنوب الشرقي — منطقة الفعاليات",
        "الحزام الحضري الشرقي",
    )
    for corridor in required_corridors:
        assert corridor in source, f"Missing continuous city corridor: {corridor}"


def test_masterplan_corridors_are_drivable_arterial_or_highway_routes():
    source = Path("scripts/world_expansion.gd").read_text(encoding="utf-8")
    assert source.count('"arterial", 15.0') >= 4
    assert '"highway", 17.0' in source
    assert "continuous city arterials" in source
