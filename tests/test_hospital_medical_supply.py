from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "scripts" / "main.gd").read_text(encoding="utf-8")
EMS = (ROOT / "scripts" / "systems" / "ems_hospital.gd").read_text(encoding="utf-8")


class HospitalMedicalSupplyTests(unittest.TestCase):
    def test_stockroom_interaction_calls_real_issue_handler(self):
        self.assertIn('"medical_store": _issue_hospital_medical_supply()', MAIN)

    def test_issue_requires_ems_membership_and_active_duty(self):
        self.assertIn('not in ["EMS", "Medical"]', MAIN)
        self.assertIn('not bool(ems_hospital.get("on_duty"))', MAIN)
        self.assertIn('str(ems_hospital.get("current_rank")) == "مواطن"', MAIN)

    def test_offline_issue_is_limited_to_one_per_day_and_saved(self):
        self.assertIn('GameCore.add_inventory_item("medical_kit", 1)', MAIN)
        self.assertIn('GameCore.profile["medical_supply_issue_day"] = today', MAIN)
        self.assertIn('GameCore.profile["medical_supply_issued_today"] = true', MAIN)
        self.assertIn('GameCore.save_local()', MAIN)

    def test_online_store_does_not_fake_a_server_inventory_grant(self):
        self.assertIn('if not ApiClient.access_token.is_empty():', MAIN)
        self.assertIn("ApiClient.issue_medical_supply()", MAIN)

    def test_medical_kit_must_be_consumed_before_treatment_bonus(self):
        use_start = EMS.index("func _use_kit() -> void:")
        use_end = EMS.index("\nfunc _load_patient()", use_start)
        use_kit = EMS[use_start:use_end]
        consume_local = use_kit.index('GameCore.use_inventory_item("medical_kit", 1)')
        health_bonus = use_kit.index("patient_hp = mini(100,patient_hp+22)")
        self.assertLess(consume_local, health_bonus)
        self.assertIn('ApiClient.treat_rp_emergency_patient(int(active_call.get("id",0)), "medical_kit")', use_kit)


if __name__ == "__main__":
    unittest.main()
