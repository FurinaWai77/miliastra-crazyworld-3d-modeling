"""Composition controls and complete/partial evaluated audit reports."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import audit_scene as audit
from doctor import find_blender


class AuditCoverageTests(unittest.TestCase):
    def test_budget_cannot_be_silently_skipped(self):
        for args in (["--budget", "-1"], ["--budget", "5"],
                     ["--budget", "5", "--request", "scene.request", "--checks", "grounding"]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                audit.parse_args(["--blend", "scene.blend", *args])

    def test_skyline_uses_street_level_not_foundation_depth(self):
        verts = {i: [(i * 5, 0, 3), (i * 5 + 3, 3, z)] for i, z in enumerate((7, 7, 7, 11))}
        names = {i: f"house_{i}" for i in verts}
        names[4] = "foundation"
        for depth in (0.25, 10):
            verts[4] = [(-2, -2, 3 - depth), (22, 6, 3)]
            result = audit.check_composition(verts, names, scene_scale="town", composition_goals=("landmark",))
            self.assertEqual(result["skyline_base_source"], "ground_top_median")
            self.assertEqual(result["skyline_base_z_m"], 3)
            self.assertEqual(result["skyline_ratio"], 2)
            self.assertNotIn("flat_skyline", [w["code"] for w in result["warnings"]])
        explicit = audit.check_composition(verts, names, ground_z=0)
        self.assertEqual(explicit["skyline_base_source"], "explicit")
        self.assertEqual(explicit["skyline_ratio"], 1.57)
        names[4] = "anonymous"
        inferred = audit.check_composition(verts, names)
        self.assertEqual(inferred["skyline_base_source"], "architecture_base_median")
        self.assertEqual(inferred["skyline_ratio"], 2)

    def test_skyline_uses_both_middle_heights(self):
        verts = {i: [(i * 6, 0, 0), (i * 6 + 3, 3, z)] for i, z in enumerate((3, 3, 6, 9))}
        result = audit.check_composition(verts, {}, scene_scale="town", composition_goals=("landmark",))
        self.assertEqual(result["arch_median_height_m"], 4.5)
        self.assertEqual(result["skyline_ratio"], 2)
        self.assertNotIn("flat_skyline", [w["code"] for w in result["warnings"]])

    def test_renaming_only_changes_keyword_estimates(self):
        verts = {k: [(0, 0, 0), (1, 1, 1)] for k in (11, 12, "12", 13)}
        names = {11: "crate", 12: "item", "12": "item", 13: "item"}
        kwargs = {"meta": {13: (501, "")}, "catalog_text": {501: "木质桌椅"}}
        initial = audit.check_composition(verts, names, **kwargs)
        self.assertEqual(initial["living_detail_method"], "keyword_heuristic")
        self.assertEqual(initial["living_detail_sources"], {"catalog": 1, "name": 1})
        names[11] = "item"
        after = audit.check_composition(verts, names, **kwargs)
        self.assertEqual(after["living_detail_ratio"], 0.25)
        ids = audit.parse_args(["--blend", "test.blend", "--detail-ids", "11,12,501"]).detail_ids
        for name in ("crate", "item"):
            names[11] = name
            explicit = audit.check_composition(verts, names, detail_ids=ids, **kwargs)
            self.assertEqual(explicit["living_detail_method"], "entity_ids")
            self.assertEqual(explicit["living_detail_sources"], {"entity_id": 2})
            self.assertEqual(explicit["living_detail_ratio"], 0.5)
            self.assertEqual(explicit["warnings"][0]["code"], "unknown_detail_ids")
            self.assertEqual(explicit["warnings"][0]["sample"], [501])

    def test_foliage_counts_as_detail(self):
        shrub = audit.check_composition({1: [(0, 0, 0), (1, 1, 1)]}, {1: "灌木"})
        self.assertEqual(shrub["living_detail_count"], 1)

    def test_small_scene_scale_boundary_and_override(self):
        verts = {i: [(0, 0, 0), (1, 1, 1)] for i in range(45)}
        self.assertEqual(audit.check_composition(verts, {})["scene_scale"], "prop")
        verts[45] = verts[0]
        self.assertEqual(audit.check_composition(verts, {})["scene_scale"], "cottage")
        self.assertEqual(audit.check_composition(verts, {}, scene_scale="prop")["scene_scale"], "prop")

    def test_delivery_distinguishes_execution_mismatch_and_review(self):
        checks = {k: {} for k in audit.VALID_CHECKS}
        checks["integrity"]["roundtrip"] = {"status": "mismatch"}
        checks["clipping"]["candidates_truncated"] = True
        self.assertTrue(audit.audit_coverage(checks)["complete"])
        self.assertEqual(set(audit.audit_decision(checks)["blockers"]),
                         {"truncated_lists", "roundtrip_not_verified"})
        checks["integrity"]["roundtrip"]["status"] = "verified"
        checks["clipping"]["candidates_truncated"] = False
        checks["grounding"]["warnings"] = [{"code": "planting_count_mismatch"}]
        self.assertIn("planting_count_mismatch", audit.audit_decision(checks)["blockers"])
        checks["grounding"] = {"total_candidate_count": 2}
        self.assertEqual(audit.audit_decision(checks)["status"], "review_required")
        checks["grounding"] = {}
        self.assertEqual(audit.audit_decision(checks)["status"], "ready_for_visual_review")
        self.assertEqual(audit.audit_decision(checks)["delivery"], "not_assessed")

    def test_collision_and_explicit_background(self):
        catalog = {20001198: "乔木3 树木", 20001307: "方形石质平台2", 20001477: "盆栽",
                   20001191: "藤蔓 植被 藤蔓 vine", 20001197: "荷花 植被 荷花 blossom flora flower"}
        entities = [{"prefab_id": pid, "entity_id": pid, "name": "街角",
                     "collision": {"is_active": pid != 20001307}} for pid in catalog]
        entities.append({"prefab_id": 20001352, "name": "栈道·剪刀撑", "collision": {"is_active": False}})
        for mode in ("town", "auto", "gameplay", "interior"):
            metrics, warnings = audit.analyze_request_entities(entities, mode, catalog)
            self.assertEqual({w["code"] for w in warnings},
                             {"plant_collision_enabled", "walkable_collision_disabled"})
            self.assertEqual(metrics["plant_collision_enabled_count"], 4)
            self.assertEqual({r["key"] for r in metrics["collision_review"]["plant_enabled"]},
                             {20001198, 20001477, 20001191, 20001197})
            self.assertEqual(metrics["walkable_collision_disabled_count"], 1)
            self.assertEqual(metrics["collision_review"]["walkable_disabled"][0]["key"], 20001307)
        names = {1: "倚山坊·山窗", 2: "Bridge", 3: "远山·西"}
        meshes = {i: [(i, 0, 0), (i+3, 3, 5)] for i in names}
        self.assertEqual(audit.check_composition(meshes, names)["backdrop_cliffs"], 1)

    def test_grounding_option_ranges(self):
        args = ["--blend", "test.blend"]
        for option in ("--ground-z", "--gap-threshold"):
            values = ["nan", "inf", "-inf"]
            if option == "--gap-threshold":
                values.extend(["-0.01", "0"])
            for value in values:
                with self.subTest(option=option, value=value), contextlib.redirect_stderr(io.StringIO()) as err:
                    with self.assertRaises(SystemExit) as exc:
                        audit.parse_args([*args, f"{option}={value}"])
                    self.assertEqual(exc.exception.code, 2)
                    self.assertIn(f"{option} must be finite", err.getvalue())
        parsed = audit.parse_args([*args, "--ground-z=-4", "--gap-threshold=0.01"])
        self.assertEqual((parsed.ground_z, parsed.gap_threshold), (-4, 0.01))

    def test_world_ground_respects_threshold_and_five_cm_cap(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Requires Blender")
        program = f"""import sys,bpy
sys.path.insert(0, {str(SCRIPTS)!r})
import audit_scene as audit
for plane in (0.0, 100.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i, gap_mm in enumerate((-10, 0, 10, 11, 20, 21, 40, 50, 51)):
        bpy.ops.mesh.primitive_cube_add(size=.5, location=(2*i, 0, plane + .25 + gap_mm/1000))
        bpy.context.object.name = str(gap_mm)
    v,f,n = audit.extract_evaluated_meshes(bpy.context.scene)
    for threshold, expected in ((.01, [11,20,21,40,50,51]), (.02, [21,40,50,51]), (.25, [51])):
        g = audit.check_grounding(v, f, n, threshold, 50, ground_z=plane)
        actual = sorted(int(r["name"]) for r in g["full_float_candidates"])
        assert actual == expected, (plane, threshold, actual)
        assert g["world_ground_entities"] == len(n) - len(expected), g
        assert g["world_ground_tolerance_m"] == min(threshold, .05), g
    g = audit.check_grounding(v, f, n, .02, 50, ground_z=None)
    assert g["world_ground_entities"] == 0 and g["full_float_count"] == len(n), g
    assert g["world_ground_tolerance_m"] is None, g
"""
        p = subprocess.run([blender, "--background", "--factory-startup", "--disable-autoexec",
                            "--python-exit-code", "1", "--python-expr", program],
                           capture_output=True, timeout=90)
        self.assertEqual(p.returncode, 0, (p.stdout+p.stderr)[-1400:])

    def test_water_is_not_a_foundation(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Requires Blender")
        program = f"""import sys,bpy
sys.path.insert(0, {str(SCRIPTS)!r})
import audit_scene as audit
bpy.ops.wm.read_factory_settings(use_empty=True)
for name,x,z in [('water',0,1),('bridge_pier',0,3),('sea_rock',4,1),('pier2',4,3),
                 ('lake',8,1),('boat',8,3),('sea_surface',12,1),('pier3',12,3),
                 ('河面',16,1),('桥墩',16,3),('云来海·静水',20,-1),('墩A',20,1),
                 ('水体',24,-1),('墩B',24,.6)]:
    bpy.ops.mesh.primitive_cube_add(location=(x,0,z))
    bpy.context.object.name = name
bpy.data.objects['sea_surface'].name='custom'
bpy.context.view_layer.update()
v,f,n = audit.extract_evaluated_meshes(bpy.context.scene)
g = audit.check_grounding(v, f, n, .02, 50, meta={{"custom": (10005106, "custom")}})
assert set(r["name"] for r in g["full_float_candidates"]) == {{"bridge_pier","pier3","桥墩","墩A","墩B"}},g
assert g["water_bypassed_count"] == 5, g
"""
        p = subprocess.run([blender, "--background", "--factory-startup", "--disable-autoexec",
                            "--python-exit-code", "1", "--python-expr", program],
                           capture_output=True, timeout=90)
        self.assertEqual(p.returncode, 0, (p.stdout+p.stderr)[-1400:])

    def test_partial_coverage_is_explicit(self):
        coverage = audit.audit_coverage({"grounding": {}, "integrity": {}, "coplanar": {}})
        self.assertEqual(coverage["missing"], ["clipping", "composition"])
        self.assertFalse(coverage["complete"])
        self.assertEqual(coverage["truncated"], [])

    def test_default_blender_audit_keeps_totals_and_flags_truncated_lists(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Requires Blender")
        with tempfile.TemporaryDirectory() as tmp:
            blend = Path(tmp) / "pairs.blend"
            out = Path(tmp) / "audit.json"
            # Each suspended road intersects one grounded rock with the same top plane.
            setup = f"""import bpy, sys
sys.dont_write_bytecode = True
bpy.ops.object.delete()
for i in reversed(range(31)):
    bpy.ops.mesh.primitive_cube_add(location=(4*i, 0, 1))
    bpy.context.object.name = f'rock_{{i:02}}'
    bpy.ops.mesh.primitive_cube_add(location=(4*i+0.5, 0, 1.5))
    bpy.context.object.name = f'road_{{i:02}}'
    bpy.context.object.scale.z = 0.5
bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})
"""
            proc = subprocess.run(
                [blender, "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
                 "--python-expr", setup, "--python", str(SCRIPTS / "audit_scene.py"), "--",
                 "--no-plugin", "--blend", str(blend), "--out", str(out)],
                capture_output=True, timeout=120,
            )
            self.assertEqual(proc.returncode, 0, (proc.stdout + proc.stderr)[-1200:])
            report = json.loads(out.read_text(encoding="utf-8"))
        checks = report["checks"]
        self.assertEqual(set(checks), {"integrity", "composition", "grounding", "clipping", "coplanar"})
        self.assertTrue(report["coverage"]["complete"])
        self.assertEqual(report["coverage"]["truncated"], ["clipping", "coplanar", "grounding"])
        for check, rows in (("grounding", "full_float"), ("clipping", "clipping"), ("coplanar", "coplanar")):
            self.assertEqual(checks[check]["total_candidate_count"], 31, check)
            self.assertTrue(checks[check]["candidates_truncated"], check)
            self.assertEqual(len(checks[check][rows + "_candidates"]), 30)
        pairs = checks["clipping"]["clipping_candidates"]
        self.assertEqual([(p["a"][0], p["b"][0]) for p in pairs],
                         [(f"road_{i:02}", f"rock_{i:02}") for i in range(30)])


if __name__ == "__main__":
    unittest.main()
