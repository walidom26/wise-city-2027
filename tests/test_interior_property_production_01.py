from pathlib import Path
import re
import ast
import unittest

ROOT=Path(__file__).resolve().parents[1]
GEN=ROOT/"tools/blender/produce_interiors_properties_01.py"
REG=ROOT/"scripts/systems/interior_property_registry.gd"
RUNTIME=ROOT/"scripts/systems/interior_property_runtime.gd"
MAIN=ROOT/"scripts/main.gd"
MANIFEST=ROOT/"assets/models/interiors/property_interiors_01/interior_manifest.json"
PROJECT=ROOT/"project.godot"

# Static gate runs before Blender export and rejects unsafe material argument placement.
class InteriorPropertyProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=GEN.read_text(encoding="utf-8")
        cls.registry=REG.read_text(encoding="utf-8")
        cls.project=PROJECT.read_text(encoding="utf-8")
        cls.runtime=RUNTIME.read_text(encoding="utf-8")
        cls.main=MAIN.read_text(encoding="utf-8")
        import json
        cls.manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_all_requested_public_and_faction_buildings_have_floor_generators(self):
        for key in ('"police"','"army"','"guard"','"hospital"','"theatre"','"bar"','"dealership"','"trading"','"gang"'):
            self.assertIn(key,self.source)

    def test_residential_variants_are_distinct(self):
        for key in ("starter_apartment","luxury_apartment","penthouse","luxury_villa","estate_mansion"):
            self.assertIn(key,self.source)

    def test_generator_exports_independent_glb_floor_packages(self):
        self.assertIn('export_format="GLB"',self.source)
        self.assertIn('"floor":floor',self.source)
        self.assertIn('"format":"glb"',self.source)


    def test_generator_python_syntax_and_partition_material_arguments(self):
        tree=ast.parse(self.source, filename=str(GEN))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id=="partition":
                # partition(x, y, width, depth, z=0, mat=None): materials must never occupy z.
                if len(node.args) >= 5:
                    self.assertFalse(
                        isinstance(node.args[4], ast.Subscript),
                        f"Material passed as z at line {node.lineno}"
                    )
                for kw in node.keywords:
                    if kw.arg=="z":
                        self.assertFalse(isinstance(kw.value, ast.Subscript),
                                         f"Material passed as z at line {node.lineno}")


    def test_manifest_has_36_unique_lfs_backed_floor_packages(self):
        self.assertEqual(self.manifest.get("count"),36)
        assets=self.manifest.get("assets",[])
        self.assertEqual(len(assets),36)
        paths=set()
        for asset in assets:
            path=ROOT/asset["path"].replace("res://","")
            self.assertTrue(path.is_file(),asset["path"])
            pointer=path.read_text(encoding="utf-8")
            self.assertIn("version https://git-lfs.github.com/spec/v1",pointer)
            self.assertRegex(pointer,r"oid sha256:[0-9a-f]{64}")
            match=re.search(r"size (\d+)",pointer)
            self.assertIsNotNone(match,asset["path"])
            self.assertGreater(int(match.group(1)),5000,asset["path"])
            paths.add(asset["path"])
        self.assertEqual(len(paths),36)

    def test_runtime_loads_floors_builds_architecture_collision_and_exit_ui(self):
        for token in ("open_building","change_floor","request_floor_access","create_trimesh_shape","StaticBody3D","FloorControlPanel","exit_requested"):
            self.assertIn(token,self.runtime)

    def test_city_landmarks_use_generated_interior_runtime(self):
        for token in ('"Police": return "police"','"Mountain Military": return "army"','"Republican Guard": return "guard"','"Hospital": return "hospital"','"Theatre": return "theatre"','"Auction Hall", "Car Market": return "dealership"','"Trading Center": return "trading"','"Bar": return "bar"','"Gang HQ": return "gang"','"Apartment": return "starter_apartment"','open_building','_interior_access_context','not active_generated_building_id.is_empty()'):
            self.assertIn(token,self.main)


    def test_partitions_leave_walkable_door_clearance(self):
        self.assertIn("door_clear_width=1.35",self.source)
        self.assertIn('wall("Interior partition"',self.source)
        self.assertIn("center_offset=door_clear_width*0.5+segment*0.5",self.source)

    def test_no_asset_is_marked_approved_before_visual_review(self):
        self.assertIn("generated_pending_visual_review_Godot_import_collision_lighting_and_mobile_profiling",self.source)
        self.assertNotIn('"status":"approved"',self.source)

    def test_registry_has_access_and_floor_loading(self):
        for token in ("get_floor_scene","can_access","request_floor_access","access_denied","floor_unavailable","FACTION_FLOOR_RANKS"):
            self.assertIn(token,self.registry)

    def test_registry_is_registered_as_autoload(self):
        self.assertIn('InteriorPropertyRegistry="*res://scripts/systems/interior_property_registry.gd"',self.project)

if __name__=="__main__":
    unittest.main()
