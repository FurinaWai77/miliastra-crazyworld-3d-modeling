"""End-to-end signature vista checks on deterministic Blender geometry."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from doctor import find_blender


class VisibilityTests(unittest.TestCase):
    def test_visibility(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Blender is required for visibility checks")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blend = root / "scene.blend"
            output = root / "visibility.json"
            request = root / "scene.request"
            request.write_text("{}", encoding="utf-8")
            vistas = [
                dict(name=name, location=[x * 20, 0, 0], target=[x * 20, 10, 0], lens=36)
                for x, name in enumerate(["clear", "partial", "blocked", "cropped", "small", "outside"])
            ]
            cameras = root / "scene.request.vistas.json"
            cameras.write_text(json.dumps({"vistas": vistas}), encoding="utf-8")
            setup = """
import bpy
from math import pi
bpy.ops.wm.read_factory_settings(use_empty=True)
def plane(name, x, depth, size):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(x, depth, 0), rotation=(pi/2, 0, 0))
    bpy.context.object.name = name
for x in (0, 20, 40, 65):
    plane('Hero', x, 10, 5)
plane('Tiny', 80, 10, 0.5)
plane('Behind', 0, 12, 6)
plane('Hidden', 0, 5, 4)
bpy.context.object.hide_render = True
plane('RenderOnly', 0, 5, 3)
bpy.context.object.hide_viewport = True
plane('Half', 18.75, 5, 2.5)
plane('Full', 40, 5, 3)
"""
            cli = [blender, "--factory-startup", "--background", "--disable-autoexec",
                   "--python-exit-code", "1", "--python-expr", "import sys; sys.dont_write_bytecode = True"]
            setup += f"bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})"
            subprocess.run([*cli, "--python-expr", setup], check=True, capture_output=True)
            original = blend.read_bytes()
            check = [*cli, "--python", str(SCRIPTS / "check_visibility.py"), "--",
                     "--blend", str(blend), "--out", str(output), "--subject-prefix", "Hero",
                     "--subject-prefix", "Tiny", "--width", "800", "--samples", "40"]
            subprocess.run([*check, "--height", "800", "--request", str(request)], check=True, capture_output=True)
            self.assertEqual(blend.read_bytes(), original)
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(report["grid"], [40, 40])
            self.assertEqual(report["render_only_candidates"], {"count": 1, "sample": ["RenderOnly"]})
            views = {v["name"]: v for v in report["views"]}
            for name, fraction, blockers in (("clear", 1, {}), ("partial", .5, {"Half": 200}),
                                             ("blocked", 0, {"Full": 400})):
                view = views[name]
                self.assertEqual(view["isolated_hits"], 400)
                self.assertEqual(view["visible_fraction"], fraction)
                self.assertEqual(view["frame_fraction"], fraction / 4)
                self.assertEqual(view["occluders"], blockers)
            self.assertIn("touches_frame_edge", views["cropped"]["warnings"])
            self.assertIn("few_subject_samples", views["small"]["warnings"])
            self.assertIsNone(views["outside"]["visible_fraction"])
            self.assertIn("no_subject_samples", views["outside"]["warnings"])

            subprocess.run([*check, "--height", "400", "--cameras", str(cameras), "--vista", "partial"],
                           check=True, capture_output=True)
            wide = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(wide["grid"], [40, 20])
            view, = wide["views"]
            self.assertEqual(view["name"], "partial")
            self.assertEqual(view["visible_fraction"], .5)
            self.assertEqual(view["frame_fraction"], .25)


if __name__ == "__main__":
    unittest.main()
