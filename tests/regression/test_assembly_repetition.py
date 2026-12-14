"""Whole-building composition checks across independently placed parts."""
import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import audit_scene


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        self.meshes, self.names, self.angles = {}, {}, {}

    def shop(self, tag, *, floors=1, yaw=0, scale=1, door=0, wing=False, roof=True):
        offset = len(self.meshes) * 3
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

        def box(label, xs, ys, zs):
            key = len(self.meshes) + 1
            self.names[key] = f"{tag}·{label}"
            self.angles[key] = yaw
            self.meshes[key] = [
                (offset + scale * (x*c + y*s), scale * (y*c - x*s), z*scale)
                for x, y, z in itertools.product(xs, ys, zs)
            ]

        for i in range(floors):
            box(f"主体{i}", (-4, 4), (-3, 3), (3*i, 3*i + 3))
            box("窗·西", (-3, -2), (-3.2, -3), (3*i + 1, 3*i + 2))
        box("格心门", (door - .7, door + .7), (-3.2, -3), (0, 2.4))
        if roof:
            box("屋顶", (-5, 5), (-4, 4), (3*floors, 3*floors + 2))
        if wing:
            box("侧翼", (4, 8), (-2, 2), (0, 3))

    def check_scene(self, **kwargs):
        return audit_scene.check_composition(self.meshes, self.names, yaws=self.angles, **kwargs)

    def test_rotated_and_rescaled_copy_ignores_dressing_and_prefab_ids(self):
        self.shop("甲")
        self.shop("乙", scale=1.4, yaw=37)
        self.names[99] = "乙·招牌"
        self.meshes[99] = [(0, 0, 0), (2, 1, 5)]
        result = self.check_scene(meta={k: (20000000+k, name) for k, name in self.names.items()})
        self.assertEqual(result["assembly_count"], 2)
        self.assertEqual(result["assembly_repetition_candidates"][0]["kind"], "shape")
        self.assertIn("assembled_building_repetition", [w["code"] for w in result["warnings"]])

    def test_shared_storefront_across_different_floor_counts(self):
        for n in (1, 2, 3):
            self.shop(f"铺{n}", floors=n)
        self.shop("拐角", door=2.5)
        result = self.check_scene()
        self.assertEqual(result["assembly_repetition_candidates"], [
            {"kind": "opening_roof", "count": 3, "buildings": ["铺1", "铺2", "铺3"]},
        ])

    def test_partitioned_body_has_same_occupied_volume(self):
        self.shop("A")
        self.shop("B")
        body = self.meshes[5]
        self.meshes[5] = [(min(x, 12), y, z) for x, y, z in body]
        self.meshes[9] = [(max(x, 12), y, z) for x, y, z in body]
        self.names[5], self.names[9] = "B·主楼墙体1", "B·主楼墙体2"
        self.names[8] = "B·瓦顶"
        self.angles[9] = 0
        report = self.check_scene(expected_assemblies=2)
        self.assertEqual(report["assembly_repetition_candidates"],
                         [{"kind": "shape", "count": 2, "buildings": ["A", "B"]}])

    def test_distinct_entrance_and_wing_are_visible_changes(self):
        self.shop("A")
        self.shop("B", door=2.5)
        self.shop("C", wing=True)
        self.assertEqual(self.check_scene()["assembly_repetition_count"], 0)

    def test_incomplete_building_and_untagged_parts_do_not_pass_coverage(self):
        self.shop("A", roof=False)
        self.shop("B")
        self.names[99] = "roof"
        self.meshes[99] = [(2, 0, 2), (4, 3, 5)]
        result = self.check_scene(expected_assemblies=2)
        self.assertEqual(result["assembly_names"], ["B"])
        self.assertIn("assembly_count_mismatch", [w["code"] for w in result["warnings"]])

    def test_planned_count_includes_open_pavilions(self):
        args = audit_scene.parse_args(["--blend", "scene.blend", "--expected-assemblies", "3"])
        self.shop("茶楼")
        for tag in ("东亭", "西亭"):
            self.shop(tag)
            for key, name in self.names.items():
                if name.startswith((tag + "·窗", tag + "·格心门")):
                    self.names[key] = tag + "·栏杆"
        result = self.check_scene(expected_assemblies=args.expected_assemblies)
        self.assertEqual(result["expected_assemblies"], 3)
        self.assertEqual(result["assembly_count"], 3)
        self.assertEqual(result["assemblies_with_openings"], 1)
        self.assertEqual([row["kind"] for row in result["assembly_repetition_candidates"]], ["shape"])
        self.assertNotIn("assembly_count_mismatch", [w["code"] for w in result["warnings"]])

    def test_truncation_keeps_total_and_coverage(self):
        for tag in "ABC":
            self.shop(tag)
        result = self.check_scene(max_findings=1)
        self.assertEqual(result["assembly_repetition_count"], 2)
        self.assertEqual(len(result["assembly_repetition_candidates"]), 1)
        self.assertEqual(audit_scene.audit_coverage({"composition": result})["truncated"], ["composition"])


if __name__ == "__main__":
    unittest.main()
