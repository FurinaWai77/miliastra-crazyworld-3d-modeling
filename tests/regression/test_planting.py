"""Vegetation collision coverage and per-root grounding for custom plants."""
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import audit_scene as audit
from doctor import find_blender
from planting import is_rooted, is_vegetation


class PlantingTests(unittest.TestCase):
    def test_english_and_legacy_plant_tags(self):
        for root, crown in [("Rooted·Tree01·Trunk", "Foliage·Tree01·Crown"),
                            ("地栽·乔木01·树干", "植被·乔木01·树冠")]:
            with self.subTest(root=root):
                self.assertTrue(is_rooted(root, "Cube"))
                self.assertFalse(is_rooted(crown, "乔木"))
                self.assertTrue(is_vegetation(crown, "Cube"))
                self.assertTrue(is_vegetation(root, "Cube"))

    def test_non_ground_plants_and_empty_supports(self):
        for label in ("藤蔓", "荷花", "水草", "攀缘植物", "盆栽", "盆景"):
            with self.subTest(label=label):
                self.assertTrue(is_vegetation("街角", label))
                self.assertFalse(is_rooted("街角", label))
        for label in ("石质花盆 植被", "木质盆栽架 植被", "藤蔓架 植被", "石质花坛"):
            self.assertFalse(is_vegetation("街角", label), label)

    def test_plant_parts_keep_individual_collision_flags(self):
        names = ["地栽·乔木01·树干", "植被·乔木01·枝条", "植被·乔木01·树冠", "植被·藤蔓"]
        entities = [{"entity_id": i, "prefab_id": 10009001, "name": name,
                     "collision": {"is_active": i != 1}} for i, name in enumerate(names, 1)]
        metrics, _ = audit.analyze_request_entities(entities, catalog_text={10009001: "立方体"})
        self.assertEqual([r["key"] for r in metrics["collision_review"]["plant_enabled"]], [2, 3, 4])
        self.assertEqual([n for n in names if is_rooted(n, "")], names[:1])

    def test_voxel_tree_has_one_root_under_low_crown(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Requires Blender")
        program = f"""import sys,bpy
sys.path.insert(0, {str(SCRIPTS)!r})
from audit_scene import check_grounding, extract_evaluated_meshes
bpy.ops.wm.read_factory_settings(use_empty=True)
meta = {{1: (20001038, "草台"), 2: (10009001, "地栽·乔木01·树干"), 3: (10009001, "植被·乔木01·树冠")}}
for key, size, z in [(1, 6, 0), (2, .25, 3.125), (3, .5, 3.5)]:
    bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, z))
    bpy.context.object["gil_entity_id"] = str(key)
    bpy.context.object.update_tag()
    if key == 1:
        bed = bpy.context.object
bpy.context.view_layer.update()
v,f,n = extract_evaluated_meshes(bpy.context.scene)
g = check_grounding(v, f, n, .02, 50, meta=meta, bed_inverse={{1: bed.matrix_world.inverted()}})
assert g["planting_count"] == 1 and not g["planting_candidates"], g
assert g["planting_pairs"] == {{"10009001/20001038": 1}}, g
meta[2] = (10009001, "Rooted·Tree01·Trunk")
meta[3] = (10009001, "Foliage·Tree01·Crown")
english = check_grounding(v, f, n, .02, 50, meta=meta, bed_inverse={{1: bed.matrix_world.inverted()}})
assert english["planting_pairs"] == g["planting_pairs"], english
assert english["planting_count"] == 1 and not english["planting_candidates"], english
"""
        proc = subprocess.run([blender, "--background", "--factory-startup", "--disable-autoexec",
                               "--python-exit-code", "1", "--python-expr", program],
                              capture_output=True, timeout=90)
        self.assertEqual(proc.returncode, 0, (proc.stdout + proc.stderr)[-1600:])


if __name__ == "__main__":
    unittest.main()
