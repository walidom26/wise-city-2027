#!/usr/bin/env python3
"""Ensure every authored hospital-room and medical-equipment GLB is used in the hospital."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")

HOSPITAL_ROOM = [
    "hospital-bed", "iv-drip-stand", "patient-monitor", "privacy-curtain",
    "wheelchair", "overbed-table", "bedside-cabinet", "crash-cart",
    "ventilator", "stretcher", "exam-light", "bedhead-panel",
]
MEDICAL_EQUIPMENT = [
    "ecg-machine", "ultrasound-machine", "mobile-x-ray", "mri-scanner",
    "ct-scanner", "operating-table", "surgical-light", "aed-defibrillator",
    "oxygen-concentrator", "infant-incubator", "physician-scale",
    "examination-couch",
]


def test_all_24_authored_hospital_assets_are_integrated():
    for asset_id in HOSPITAL_ROOM:
        call = f'_add_vinish_hospital_asset("hospital_room","{asset_id}"'
        assert call in SOURCE, f"hospital room asset is not integrated: {asset_id}"
    for asset_id in MEDICAL_EQUIPMENT:
        call = f'_add_vinish_hospital_asset("medical_equipment","{asset_id}"'
        assert call in SOURCE, f"medical equipment asset is not integrated: {asset_id}"
    assert "func _add_vinish_hospital_asset(" in SOURCE
    assert 'instance.add_to_group("hospital_vinish_assets")' in SOURCE
    assert 'instance.set_meta("asset_license", "CC BY 4.0")' in SOURCE
    assert 'instance.set_meta("asset_origin", "vinish.dev")' in SOURCE


def test_player_facing_hospital_has_no_box_furniture_placeholders():
    for placeholder in [
        'Hospital_PharmaceuticalCabinet',
        'Hospital_UpperNurseStation',
        'Hospital_UpperOfficeDesk',
    ]:
        assert placeholder not in SOURCE, f"primitive hospital furniture remains: {placeholder}"
