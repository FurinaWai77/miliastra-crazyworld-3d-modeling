"""Exercise dressing comparisons on real geometry and named cameras."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from check_dressing import bind_groups, compare, resolve_groups, summarize
from doctor import find_blender


class DressingTests(unittest.TestCase):
    def test_whole_group_reflection_and_height(self):
        a = {"灯": (-2, 0, 0), "箱": (1, 1, 0)}
        self.assertEqual(compare(a, {"灯": (2, 0, 0), "箱": (-1, 1.1, 0)}, .2), "mirror_x")
        self.assertIsNone(compare(a, {"灯": (2, 0, 0), "箱": (1, 1, 0)}, .2))
        self.assertIsNone(compare(a, {**a, "灯": (-2, 0, 1)}, .2))
        self.assertIsNone(compare(a, {"灯": (-2, 0, 0)}, .2))

    def test_unique_instances_and_review_order(self):
        groups = {k: dict(kind="店", offsets_m={"灯": [2, 0, 0]}, prefabs={"灯": i})
                  for i, k in enumerate("ABC")}
        views = [dict(name="近", hits={"A": 5000, "B": 1}),
                 dict(name="中", hits={"A": 80, "C": 90}), dict(name="远", hits={"C": 40})]
        result = summarize(groups, views, .25)
        row, = result["candidates"]
        self.assertEqual(row["first_seen"], {"A": "近", "B": "近", "C": "中"})
        self.assertEqual([t["vista"] for t in row["together"]], ["中", "近"])
        self.assertEqual(result["summary"]["店"], dict(groups=3, layouts=1, prefab_combinations=3))
        groups["C"]["kind"] = "仓"
        groups["B"]["offsets_m"] = {"灯": [0, 2, 0]}
        self.assertEqual(summarize(groups, views, .25)["candidates"], [])

    def test_hidden_exemplar_cannot_decide_visible_pairs(self):
        for views in ([dict(name="同屏", hits={"B": 3, "C": 5})],
                      [dict(name="起点", hits={"B": 3}), dict(name="终点", hits={"C": 5})]):
            with self.subTest(views=views):
                groups = {g: dict(kind="店", offsets_m={"灯": [x, 0, 0]}, prefabs={})
                          for g, x in zip("ABC", [2, 1.8, 2.2])}
                report = summarize(groups, views, .25)
                self.assertEqual(report["summary"]["店"]["layouts"], 1)
                self.assertEqual(report["candidates"], [])
                groups["B"]["offsets_m"]["灯"] = [-2.4, 0, 0]
                report = summarize(groups, views, .25)
                self.assertEqual(report["summary"]["店"]["layouts"], 2)
                row, = report["candidates"]
                self.assertEqual(row["members"], {"B": "example", "C": "mirror_x"})
                self.assertEqual(row["first_seen"], {"B": views[0]["name"], "C": views[-1]["name"]})
                self.assertEqual([v["second_hits"] for v in row["together"]], [3] if len(views) == 1 else [])

    def test_only_matching_pairs_contribute_to_ranking(self):
        groups = {g: dict(kind="店", offsets_m={"灯": [x, 0, 0]}, prefabs={})
                  for g, x in zip("ABCD", [2, 2.2, 2.4, 2.2])}
        views = [dict(name="街", hits={"A": 100, "B": 3, "C": 90, "D": 6})]
        rows = summarize(groups, views, .25)["candidates"]
        self.assertEqual([set(row["members"]) for row in rows], [set("ABD"), set("BCD")])
        self.assertEqual([row["together"][0]["second_hits"] for row in rows], [6, 6])

    def test_missing_manifest_or_unmatched_object(self):
        for plan in ({}, {"groups": []}, {"groups": [
                dict(id="街01", kind="店", anchor="missing", members={"灯": 3})]}):
            with self.assertRaises(ValueError):
                resolve_groups(plan, [])

    def test_blender_scene(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Blender required")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blend = root / "shops.blend"
            cameras, plan, out = (root / f"{n}.json" for n in ("views", "groups", "result"))
            cli = [blender, "--factory-startup", "--background", "--disable-autoexec",
                   "--python-exit-code", "1", "--python-expr", "import sys; sys.dont_write_bytecode=True"]
            setup = """
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
def box(i, name, x, y, a):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x,y,0), rotation=(0,0,a))
    obj = bpy.context.object
    obj.name = name
    obj['gil_entity_id'] = i
    obj['gil_entity_name'] = name
    obj['gil_prefab_id'] = i+100
for i,x,a in [(1,-2,0),(3,2,math.pi),(5,30,0)]:
    box(i, 'shop', x, 10, a)
    box(i+1, 'lamp'+str(i), x + math.cos(a)*1.25, 10 if i!=5 else 12, a)
bpy.ops.mesh.primitive_cube_add(size=3, location=(30,5,0))
"""
            setup += f"bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})"
            subprocess.run([*cli, "--python-expr", setup], check=True, capture_output=True)
            before = blend.read_bytes()
            cameras.write_text(json.dumps([dict(name=n, location=[x, 0, 0], target=[x, 10, 0], lens=36)
                                           for n, x in [("blocked", 30), ("market", 0), ("return", 0)]]))
            groups = [dict(id=str(i), kind="stall", anchor=i, members={"lamp": "lamp"+str(i)})
                      for i in (1, 3, 5)]
            bound = bind_groups(groups, blend)
            plan.write_text(json.dumps(bound))
            cmd = [*cli, "--python", str(SCRIPTS / "check_dressing.py"), "--", "--blend", str(blend),
                   "--cameras", str(cameras), "--groups", str(plan), "--out", str(out), "--samples", "80",
                   "--vista", "market", "--vista", "return", "--vista", "blocked"]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(blend.read_bytes(), before)
            report = json.loads(out.read_bytes())
            self.assertEqual(report["summary"]["stall"]["layouts"], 2)
            pair, = report["candidates"]
            self.assertEqual(pair["members"], {"1": "example", "3": "same"})
            self.assertEqual(pair["first_seen"], {"1": "market", "3": "market"})
            self.assertEqual(report["views"][-1]["hits"], {})
            self.assertEqual(report["blend_sha256"], bound["blend_sha256"])
            original_report = out.read_bytes()

            def reject(command, invalid, reason):
                plan.write_text(json.dumps(invalid))
                failed = subprocess.run(command, capture_output=True)
                self.assertNotEqual(failed.returncode, 0)
                self.assertIn(reason, failed.stdout + failed.stderr)
                self.assertEqual(out.read_bytes(), original_report)

            reject(cmd, dict(groups=groups), b"blend_sha256")
            reject(cmd, dict(bound, blend_sha256="0" * 64), b"blend_sha256")
            request = root / "shops.request"
            Path(str(request) + ".vistas.json").write_bytes(cameras.read_bytes())
            req_cmd = [("--request" if t == "--cameras" else str(request) if t == str(cameras) else t)
                       for t in cmd]
            entities = [dict(entity_id=i, name="shop" if i % 2 else f"lamp{i-1}", prefab_id=i+100)
                        for i in range(1, 7)]
            request.write_text(json.dumps(dict(entities=entities)))
            paired = bind_groups(groups, blend, request)
            plan.write_text(json.dumps(paired))
            subprocess.run(req_cmd, check=True, capture_output=True)
            original_report = out.read_bytes()
            for field, value in (("name", "pier"), ("prefab_id", 999)):
                changed = [dict(entities[0], **{field: value}), *entities[1:]]
                request.write_text(json.dumps(dict(entities=changed)))
                reject(req_cmd, paired, b"request_sha256")
                reject(req_cmd, bind_groups(groups, blend, request), b"differs from request")
            groups[0]["anchor"] = "shop"
            reject(cmd, bound, b"ambiguous entity")
            self.assertEqual(blend.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
