from pathlib import Path
import re
import ast
import unittest

ROOT=Path(__file__).resolve().parents[1]
GEN=ROOT/"tools/blender/produce_interiors_properties_01.py"
REG=ROOT/"scripts/systems/interior_property_registry.gd"
PROJECT=ROOT/"project.godot"

# Static gate runs before Blender export and rejects unsafe material argument placement.
class InteriorPropertyProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=GEN.read_text(encoding="utf-8")
        cls.registry=REG.read_text(encoding="utf-8")
        cls.project=PROJECT.read_text(encoding="utf-8")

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
