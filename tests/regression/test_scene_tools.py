"""Focused tests for Assembly, collision/climbable, spline_line, scatter_avoid, and voxel_art (no Blender needed)."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from scene_builder import Assembly, MiliastraSceneBuilder, P_BOX
from voxel_art import merge_voxels_3d, parse_voxels
import audit_scene
import prefab_shape
import render_preview


class SceneToolsTests(unittest.TestCase):
    def test_collision_and_climbable_flags_propagate(self):
        b = MiliastraSceneBuilder("flags")
        b.box("floor", "pad", 0, 2, 0, 2, 0, 0.2, (1, 1, 1, 1), collision=True, climbable=False)
        b.box("decor", "mural", 0, 1, 0, 0.1, 0, 1, (1, 0, 0, 1), collision=False, climbable=False)
        self.assertEqual(b.entities[0]["collision"], {"is_active": True, "penetrable": False})
        self.assertEqual(b.entities[1]["collision"], {"is_active": False, "penetrable": False})

    def test_assembly_flattens_with_yaw_scale_and_mirror(self):
        asm = Assembly("gate").box("pillar", 1.0, 2.0, 0.0, 1.0, 0.0, 3.0, (0.8, 0.8, 0.8, 1.0), yaw=30.0, climbable=False)
        b = MiliastraSceneBuilder("asm_test")
        ids = b.place_assembly("arch", "g1_", asm, 10.0, 20.0, 1.0, yaw=90.0, scale=2.0, mirror_x=True)
        self.assertEqual(len(ids), 1)
        ent = b.entities[0]
        # Local center (1.5, 0.5, 1.5) -> mirror_x (-1.5, 0.5, 1.5) -> scale (-3.0, 1.0, 3.0)
        # yaw=90 clockwise => theta=-90 deg => (x', y') = (y, -x) = (1.0, 3.0)
        # world Blender (11.0, 23.0, 4.0) => GIL position (x=11.0, y=4.0, z=23.0)
        self.assertEqual(ent["position"], {"x": 11.0, "y": 4.0, "z": 23.0})
        self.assertEqual(ent["scale"], {"x": 2.0, "y": 6.0, "z": 2.0})
        self.assertEqual(ent["rotation"]["y"], 60.0)  # -30 + 90
        self.assertEqual(ent["collision"], {"is_active": True, "penetrable": False})

    def test_spline_line_and_scatter_avoid(self):
        b = MiliastraSceneBuilder("curve_test")
        ids = b.spline_line("road", "seg_", P_BOX, [(0, 0), (5, 0), (10, 5)], z_floor=0.0, spacing=1.5, climbable=False)
        self.assertGreaterEqual(len(ids), 6)
        self.assertTrue(all(e["collision"]["penetrable"] is False for e in b.entities))

        placed = b.scatter_avoid(
            "foliage", "tree_", P_BOX, -10, -10, 10, 10, count=20,
            avoid=[(-3, -3, 3, 3), (6, 6, 3.0)], min_dist=1.5, agent_radius=1.0, seed=42, collision=False, climbable=False,
        )
        self.assertGreater(len(placed), 0)
        pts = [(e["position"]["x"], e["position"]["z"]) for e in b.entities[len(ids):]]
        for px, py in pts:
            self.assertFalse(-4 <= px <= 4 and -4 <= py <= 4)
            self.assertGreater(math.hypot(px - 6, py - 6), 4.0)
        for i, (x1, y1) in enumerate(pts):
            for x2, y2 in pts[i + 1:]:
                self.assertGreaterEqual(math.hypot(x1 - x2, y1 - y2), 1.5 - 1e-4)

        b2 = MiliastraSceneBuilder("line_flags")
        b2.run_line("wall", "r_", P_BOX, (0, 0), (4, 0), collision=True, climbable=False)
        b2.arc_line("wall", "a_", P_BOX, 0, 0, 5.0, 0.0, 0, 90, 3, collision=False, climbable=False)
        self.assertTrue(all(e["collision"] == {"is_active": True, "penetrable": False} for e in b2.entities if e["name"].startswith("r_")))
        self.assertTrue(all(e["collision"] == {"is_active": False, "penetrable": False} for e in b2.entities if e["name"].startswith("a_")))

    def test_voxel_greedy_merge_3d(self):
        # 2x2x2 red cube + 1x1x2 blue pillar = 10 raw voxels -> 2 merged cuboids
        voxels = [[x, y, z, [255, 0, 0]] for x in range(2) for y in range(2) for z in range(2)]
        voxels += [[2, 0, 0, [0, 0, 255]], [2, 0, 1, [0, 0, 255]]]
        grid = parse_voxels({"voxels": voxels})
        boxes = merge_voxels_3d(grid)
        self.assertEqual(len(boxes), 2)
        total_vol = sum((b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2]) for b in (x["bounds"] for x in boxes))
        self.assertEqual(total_vol, 10)

    def test_voxel_colors_preserve_rgb_and_reject_transparency(self):
        opaque = parse_voxels({"voxels": [[0, 0, 0, [1, 2, 3]], [1, 0, 0, [4, 5, 6, 255]]]})
        self.assertEqual(opaque, {(0, 0, 0): (1, 2, 3), (1, 0, 0): (4, 5, 6)})
        with self.assertRaisesRegex(ValueError, "opaque voxel colors"):
            parse_voxels({"voxels": [[0, 0, 0, [1, 2, 3, 0]]]})

    def test_audit_request_integrity_rules(self):
        ents = [
            {"prefab_id": 10009001, "name": "prim_stretched", "scale": {"x": 10.0, "y": 0.2, "z": 1.0}},
            {"prefab_id": 20001035, "name": "cliff_neg", "scale": {"x": -1.0, "y": 1.0, "z": 1.0}},
            {"prefab_id": 20001036, "name": "rock_stretched", "scale": {"x": 4.0, "y": 1.0, "z": 0.5}},
            {"prefab_id": 20002144, "name": "roof_ok", "scale": {"x": 1.5, "y": 1.0, "z": 1.0}, "appearance": {"opacity": 60.0}},
            {"prefab_id": 20003001, "name": "road_seg_01", "scale": {"x": 1.0, "y": 1.0, "z": 1.0}, "collision": {"is_active": False}},
        ]
        metrics, warns = audit_scene.analyze_request_entities(ents, scene_scale="town")
        codes = {w["code"] for w in warns}
        self.assertEqual(metrics["negative_scale_count"], 1)
        self.assertEqual(metrics["extreme_nonuniform_scale_count"], 1)
        self.assertEqual(metrics["semi_transparent_count"], 1)
        self.assertIn("negative_scale", codes)
        self.assertIn("extreme_nonuniform_scale", codes)
        self.assertIn("opacity_preview_caveat", codes)
        self.assertNotIn("walkable_collision_disabled", codes)

        _, gp_warns = audit_scene.analyze_request_entities(ents, scene_scale="gameplay")
        self.assertIn("walkable_collision_disabled", {w["code"] for w in gp_warns})

    def test_audit_clipping_semantics_and_catalog_fallback(self):
        cats_unnamed_rock = audit_scene._semantic_cats("prop_01", "山石 景观岩石")
        cats_road = audit_scene._semantic_cats("road_main_01")
        cats_pier = audit_scene._semantic_cats("pier_01")
        cats_house = audit_scene._semantic_cats("house_a")
        self.assertIn("rock", cats_unnamed_rock)
        self.assertEqual(audit_scene._clip_rule(cats_unnamed_rock, cats_road), "rock_or_foliage_blocking_path")
        self.assertEqual(audit_scene._clip_rule(cats_pier, cats_house), "pier_into_wall_or_building")
        self.assertIsNone(audit_scene._clip_rule(cats_pier, cats_road))

    def test_audit_adjacent_duplicate_building(self):
        def box_verts(x0, x1, y0, y1, z0, z1):
            return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]

        ent_verts = {
            1: box_verts(0, 6, 0, 5, 0, 5),
            2: box_verts(8, 14, 0, 5, 0, 5),  # edge gap 2m -> adjacent!
            3: box_verts(-25, -19, 0, 5, 0, 5),
        }
        ent_names = {1: "house_a", 2: "house_b", 3: "house_c"}
        meta = {1: (20009101, "house_a"), 2: (20009101, "house_b"), 3: (20009102, "house_c")}
        res = audit_scene.check_composition(ent_verts, ent_names, meta=meta, scene_scale="town")
        codes = {w["code"] for w in res["warnings"]}
        self.assertIn("adjacent_duplicate_building", codes)
        self.assertNotIn("repeated_building_prefab", codes)

    def test_render_preview_helpers(self):
        report = {
            "checks": {
                "grounding": {
                    "full_float_candidates": [
                        {"entity_id": 101, "name": "crate_float", "expected": False},
                        {"entity_id": 102, "name": "lantern_hang", "expected": True},
                    ]
                },
                "clipping": {"clipping_candidates": [{"a": ["201", "rock_1"], "b": ["202", "road_1"]}]},
                "coplanar": {"coplanar_candidates": [{"a": ["301", "slab_a"], "b": ["302", "slab_b"]}]},
            }
        }
        buckets = render_preview.extract_qa_overlay_targets(report)
        self.assertIn("101", buckets["unexpected_float"])
        self.assertNotIn("102", buckets["unexpected_float"])
        self.assertIn("rock_1", buckets["clipping"])
        self.assertIn("slab_b", buckets["coplanar"])

        ok_piv = render_preview.compute_prop_pivot_check((-0.5, -0.5, 0.0), (0.5, 0.5, 1.2))
        self.assertTrue(ok_piv["pivot_grounded"])
        self.assertTrue(ok_piv["pivot_centered_xy"])
        bad_piv = render_preview.compute_prop_pivot_check((2.0, 0.0, 0.4), (3.0, 1.0, 1.4))
        self.assertFalse(bad_piv["pivot_grounded"])
        self.assertFalse(bad_piv["pivot_centered_xy"])

    def test_fit_forwards_blend_mode_and_prefab_shape_classify(self):
        b = MiliastraSceneBuilder("blend_test")
        b.fit("terrace", "t_0", P_BOX, 0.0, 0.0, 0.0, w=2.0, d=2.0, h=1.0, color=(0.5, 0.6, 0.4, 1.0), blend_mode=6701)
        self.assertEqual(b.entities[0]["appearance"]["blend_mode"], 6701)

        # Right-triangle extruded along X: vertical leg at y=1, hypotenuse descending to y=0
        wedge = [
            (0.0, 0.0, 0.0), (1.0, 0.0, 0.0),
            (0.0, 1.0, 0.0), (1.0, 1.0, 0.0),
            (0.0, 1.0, 1.0), (1.0, 1.0, 1.0),
        ]
        cls, _, extr, _, env = prefab_shape.analyse(wedge, [0.0, 0.0, 0.0], [1.0, 1.0, 1.0], bins=10)
        self.assertEqual(cls, "extruded_right_triangle")
        self.assertEqual(extr, "x")
        self.assertIsNone(env)

    def test_backdrop_excludes_courtyard_rocks_and_reports_worst_pairs(self):
        def box_verts(x0, x1, y0, y1, z0, z1):
            return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]

        ent_verts = {
            1: box_verts(0, 6, 0, 6, 0, 5),      # courtyard rock (must NOT be backdrop)
            2: box_verts(0, 4, 10, 14, 0, 4),    # stone stair (must NOT be backdrop)
            3: box_verts(-30, -20, 40, 50, 0, 20),  # backdrop mountain A
            4: box_verts(-12, -2, 40, 50, 0, 22),   # backdrop mountain B (gap = 8m)
        }
        ent_names = {1: "山石0", 2: "石阶0", 3: "背景山_西", 4: "背景山_东"}
        res = audit_scene.check_composition(ent_verts, ent_names, scene_scale="town", composition_goals=("ridge",))
        self.assertEqual(res["backdrop_cliffs"], 2)
        self.assertEqual(res["backdrop_max_gap_m"], 8.0)
        self.assertEqual(len(res["backdrop_worst_pairs"]), 2)
        self.assertEqual(res["backdrop_worst_pairs"][0]["a"], "背景山_西")


if __name__ == "__main__":
    unittest.main()
