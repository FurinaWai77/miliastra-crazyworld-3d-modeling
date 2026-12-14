"""Exercise camera preflight and the evidence produced by a real preview render."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from audit_scene import audit_coverage
from doctor import find_blender
from render_preview import _is_backdrop_name, extract_qa_overlay_targets, load_custom_vistas, qa_overlay_coverage


class RenderCoverageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cameras = self.root / "scene.request.vistas.json"
        self.args = SimpleNamespace(cameras=None, request=self.root / "scene.request", require_vista=[])
        self.camera = {"name": "gate", "location": [5, -3, 2], "target": [0, 0, 1]}

    def test_required_vistas_use_original_names_and_explicit_file_takes_precedence(self):
        self.assertEqual(load_custom_vistas(self.args), [])
        self.args.require_vista = ["gate", "hall"]
        with self.assertRaisesRegex(ValueError, "gate.*hall"):
            load_custom_vistas(self.args)
        self.cameras.write_text(json.dumps({"vistas": [self.camera]}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "hall"):
            load_custom_vistas(self.args)
        self.args.cameras = self.root / "explicit.json"
        self.args.cameras.write_text(json.dumps([self.camera, dict(self.camera, name="hall")]), encoding="utf-8")
        self.assertEqual([v["name"] for v in load_custom_vistas(self.args)], ["gate", "hall"])
        self.args.require_vista = ["gate"]
        self.args.cameras.write_text(json.dumps([self.camera, self.camera]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate.*gate"):
            load_custom_vistas(self.args)

    def test_invalid_entries_are_not_silently_dropped(self):
        for bad in (None, {}, dict(self.camera, target=[1]), dict(self.camera, location=[0, 0, 1]),
                    dict(self.camera, lens=0), dict(self.camera, lens=float("nan"))):
            with self.subTest(bad=bad):
                self.cameras.write_text(json.dumps([self.camera, bad]), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, r"scene.request.vistas.json: vistas\[1\]"):
                    load_custom_vistas(self.args)
        self.cameras.write_text('{"wrong_key": []}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "vistas"):
            load_custom_vistas(self.args)

    def test_backdrop_only_matches_explicit_prefixes(self):
        for name in ("倚山坊33·主体", "玉京台·山窗", "bridge", "ridge_house", "石桥"):
            self.assertFalse(_is_backdrop_name(name))
        self.assertTrue(_is_backdrop_name("远山·峰林"))
        self.assertTrue(_is_backdrop_name("Backdrop_Rocks"))
        self.assertFalse(_is_backdrop_name("远山·峰林", ("后景·",)))
        self.assertTrue(_is_backdrop_name("后景·山", ("后景·",)))

    def test_overlay_resolves_ids_before_shared_names(self):
        buckets = extract_qa_overlay_targets({"checks": {
            "grounding": {"full_float_candidates": [{"key": 3001, "name": "灌木"}],
                          "planting_candidates": [{"key": "3002", "name": "灌木", "support_key": 2003}]},
            "clipping": {"clipping_candidates": [{"a": ["5", "柱"], "b": ["6", "柱"]}]},
            "coplanar": {"coplanar_candidates": [{"a": ["7", "柱"], "b": "唯一名称"}]},
        }})
        self.assertEqual(buckets, {"unexpected_float": {"3001"}, "planting": {"3002"},
                                   "clipping": {"5", "6"}, "coplanar": {"7", "唯一名称"}})

    def test_legacy_overlay_coverage_is_unknown(self):
        coverage = qa_overlay_coverage({"checks": {"grounding": {}}})
        self.assertIsNone(coverage["complete"])
        self.assertIsNone(coverage["truncated"])
        self.assertIsNone(coverage["total_candidate_counts"]["grounding"])
        self.assertIn("clipping", coverage["missing"])

    def test_render_manifest_and_failed_rerun(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Requires Blender 4.x/5.x")
        blend = self.root / "scene.blend"
        audit = self.root / "audit.json"
        checks = {"grounding": {"total_candidate_count": 23, "candidates_truncated": True,
                                "planting_candidates": [{"key": 1, "name": "plant"}]}}
        audit.write_text(json.dumps({"checks": checks, "coverage": audit_coverage(checks)}), encoding="utf-8")
        self.cameras.write_text(json.dumps([dict(self.camera, name="A/B"), dict(self.camera, name="A B", lens=42)]),
                                encoding="utf-8")
        setup = (
            "import bpy\n"
            "bpy.context.scene.view_settings.exposure = 1.5\n"
            "for key, name, y in [(1, 'plant', -350), (2, 'plant', 350), (3, 'sky_hill', 900)]:\n"
            "    bpy.ops.mesh.primitive_cube_add(location=(0,y,0))\n"
            "    obj = bpy.context.object\n"
            "    obj.name = obj['gil_entity_name'] = name\n"
            "    obj['gil_entity_id'] = key\n"
            f"bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})"
        )
        cmd = [blender, "--factory-startup", "--background", "--disable-autoexec", "--python-exit-code", "1",
               "--python-expr", setup,
               "--python", str(SCRIPTS / "render_preview.py"), "--", "--blend", str(blend), "--out-dir", str(self.root),
               "--engine", "cycles", "--device", "cpu", "--width", "48", "--height", "32", "--qa-overlay", str(audit),
               "--backdrop-prefix", "sky_", "--hide-backdrop", "--cameras", str(self.cameras), "--require-vista", "A/B", "--require-vista", "A B"]
        run = subprocess.run(cmd, capture_output=True, timeout=120)
        self.assertEqual(run.returncode, 0, (run.stdout + run.stderr)[-2000:])
        path = self.root / "render_manifest.json"
        manifest = json.loads(path.read_bytes())
        settings = manifest["settings"]
        self.assertEqual(settings["resolution"], [48, 32])
        self.assertEqual(settings["exposure"], 1.5)
        self.assertIn("view_transform", settings["color_management"])
        self.assertEqual(settings["lighting"], "day")
        sun = next(light for light in settings["lights"] if light["type"] == "SUN")
        self.assertIn("use_shadow", sun)
        self.assertGreater(sun["angle"], 0)
        self.assertTrue(any("shadow_soft_size" in light for light in settings["lights"] if light["type"] == "POINT"))
        views = manifest["views"]
        self.assertEqual(len(views), 9)
        self.assertEqual(manifest["qa_overlay_counts"]["planting"], 1)
        top = next(v for v in views if v["name"] == "05_top_down")
        self.assertTrue(top["hide_backdrop"])
        self.assertAlmostEqual(top["location"][2], 1 + 702 * 1.65, places=3)
        self.assertGreater(top["clip_end"], top["location"][2] + 1)
        self.assertEqual([(v["name"], v["file"], v["lens"]) for v in views if v["kind"] == "vista"],
                         [("A/B", "vista_A_B.png", 35), ("A B", "vista_A_B_2.png", 42)])
        for vista in (v for v in views if v["kind"] == "vista"):
            self.assertEqual(vista["location"], self.camera["location"])
            self.assertEqual(vista["target"], self.camera["target"])
        for view in views:
            self.assertEqual(hashlib.sha256((self.root / view["file"]).read_bytes()).hexdigest(), view["sha256"])
        coverage = manifest["qa_overlay_coverage"]
        self.assertIn("clipping", coverage["missing"])
        self.assertEqual(coverage["truncated"], ["grounding"])
        self.assertEqual(coverage["total_candidate_counts"], {"grounding": 23})
        # The visibility probe must use the same far plane as the render camera.
        self.cameras.write_text(json.dumps([{"name": "far", "location": [0, 0, 1200],
                                            "target": [0, 0, 0], "lens": 1800}]), encoding="utf-8")
        report = self.root / "visibility.json"
        subprocess.run([blender, "--factory-startup", "--background", "--disable-autoexec",
                        "--python-exit-code", "1", "--python", str(SCRIPTS / "check_visibility.py"), "--",
                        "--blend", str(blend), "--cameras", str(self.cameras), "--out", str(report),
                        "--subject-prefix", "Cube"], capture_output=True, check=True, timeout=60)
        far = json.loads(report.read_bytes())["views"][0]
        self.assertGreater(far["clip_end"], 1200)
        self.assertGreater(far["visible_hits"], 0)
        failed = subprocess.run(cmd + ["--require-vista", "exit"], capture_output=True, timeout=60)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn(b"Missing required vista", failed.stderr)
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
