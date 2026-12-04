from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "scripts" / "main.gd").read_text(encoding="utf-8")
EMS = (ROOT / "scripts" / "systems" / "ems_hospital.gd").read_text(encoding="utf-8")
API = (ROOT / "scripts" / "systems" / "api_client.gd").read_text(encoding="utf-8")
BACKEND = (ROOT / "backend" / "app" / "main.py").read_text(encoding="utf-8")


class HospitalMedicalSupplyTests(unittest.TestCase):
    def test_stockroom_interaction_calls_real_issue_handler(self):
        self.assertIn('"medical_store": _issue_hospital_medical_supply()', MAIN)

    def test_offline_issue_requires_ems_membership_and_active_duty(self):
        self.assertIn('not in ["EMS", "Medical"]', MAIN)
        self.assertIn('not bool(ems_hospital.get("on_duty"))', MAIN)
        self.assertIn('str(ems_hospital.get("current_rank")) == "مواطن"', MAIN)

    def test_offline_issue_is_limited_to_one_per_day_and_saved(self):
        self.assertIn('GameCore.add_inventory_item("medical_kit", 1)', MAIN)
        self.assertIn('GameCore.profile["medical_supply_issue_day"] = today', MAIN)
        self.assertIn('GameCore.profile["medical_supply_issued_today"] = true', MAIN)
        self.assertIn('GameCore.save_local()', MAIN)

    def test_online_store_uses_authoritative_server_issuance(self):
        handler_start = MAIN.index("func _issue_hospital_medical_supply() -> void:")
        handler_end = MAIN.index("\nfunc _use_hospital_elevator()", handler_start)
        handler = MAIN[handler_start:handler_end]
        online_branch = handler[:handler.index('if str(GameCore.profile.get("faction"')]
        self.assertIn("ApiClient.issue_medical_supply()", online_branch)
        self.assertNotIn('GameCore.add_inventory_item("medical_kit", 1)', online_branch)
        self.assertIn('func issue_medical_supply() -> Error:', API)
        self.assertIn('"/medical/supplies/issue"', API)

    def test_server_enforces_ems_duty_and_daily_allowance(self):
        self.assertIn('UniqueConstraint("account_id", "issue_day", name="uq_ems_medical_supply_daily")', BACKEND)
        self.assertIn('@app.post("/medical/supplies/issue")', BACKEND)
        self.assertIn('member.faction_id != "ems" or member.rank < 1 or not member.on_duty', BACKEND)
        self.assertIn('Daily medical supply allowance already issued', BACKEND)
        self.assertIn('action_key="ems.medical_supply_issue"', BACKEND)
        self.assertIn("from sqlalchemy.exc import IntegrityError", BACKEND)
        self.assertIn("except IntegrityError:", BACKEND)
        self.assertIn("db.rollback()", BACKEND)

    def test_medical_kit_must_be_consumed_before_treatment_bonus(self):
        use_start = EMS.index("func _use_kit() -> void:")
        use_end = EMS.index("\nfunc _load_patient()", use_start)
        use_kit = EMS[use_start:use_end]
        consume_local = use_kit.index('GameCore.use_inventory_item("medical_kit", 1)')
        health_bonus = use_kit.index("patient_hp = mini(100,patient_hp+22)")
        self.assertLess(consume_local, health_bonus)
        self.assertIn('ApiClient.treat_rp_emergency_patient(int(active_call.get("id",0)), "medical_kit")', use_kit)
        self.assertIn('["first_aid", "stabilize", "revive", "medical_kit"].has(treatment)', API)
        self.assertIn('["enroute", "on_scene", "transporting", "resolved", "cancelled"].has(status)', API)
        self.assertIn('"on_scene": "transporting", "transporting": "resolved"', BACKEND)
        self.assertIn('EMS responder must complete patient handoff at the hospital', BACKEND)
        self.assertIn("inside_hospital_interior = abs(x) <= 18.0 and -160.0 <= y <= -140.0 and -15.0 <= z <= 15.0", BACKEND)

    def test_online_incident_closes_only_after_hospital_handoff(self):
        load_start = EMS.index("func _load_patient() -> void:")
        load_end = EMS.index("\nfunc _complete_mission()", load_start)
        complete_start = EMS.index("func _complete_mission() -> void:")
        complete_end = EMS.index("\nfunc _examine()", complete_start)
        load_patient = EMS[load_start:load_end]
        complete_mission = EMS[complete_start:complete_end]
        self.assertNotIn('"resolved"', load_patient)
        self.assertIn('ApiClient.update_rp_emergency_incident(int(active_call.get("id",0)), "resolved"', complete_mission)
        self.assertIn('["enroute", "on_scene", "transporting", "resolved"]', EMS)
        self.assertLess(complete_mission.index("if not _at_hospital():"), complete_mission.index('"resolved"'))


if __name__ == "__main__":
    unittest.main()
