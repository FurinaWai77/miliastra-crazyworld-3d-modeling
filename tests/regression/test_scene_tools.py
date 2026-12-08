"""Focused tests for Assembly, collision/climbable, spline_line, scatter_avoid, and voxel_art (no Blender needed)."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from scene_builder import Assembly, MiliastraSceneBuilder, P_BOX
from voxel_art import merge_voxels_3d, parse_voxels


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


if __name__ == "__main__":
    unittest.main()
