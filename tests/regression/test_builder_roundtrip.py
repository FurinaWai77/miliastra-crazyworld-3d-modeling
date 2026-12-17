"""Real scene building, add-on extraction and source vs request budgets."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from doctor import CATALOG_NAME, find_blender, find_miliastra_assets
from export_gia import decode_gia_bytes
from scene_builder import Assembly, MiliastraSceneBuilder


class BuilderRoundtripTests(unittest.TestCase):
    def test_invalid_ids_leave_the_builder_unchanged(self):
        b = MiliastraSceneBuilder(start_id=11)
        assembly = Assembly("parts")
        for bad in (True, 0, 1.5, 2**32):
            with self.assertRaises(ValueError):
                assembly.add(bad, "bad", 0, 0, 0)
            with self.assertRaises(ValueError):
                b.add_entity("prop", bad, "bad", 0, 0, 0, 1, 1, 1)
        self.assertEqual(assembly.items, [])
        self.assertEqual(b.entities, [])
        self.assertEqual(b.next_id, 11)
        self.assertEqual(b.categories, {})

    def run_cli(self, *cmd):
        p = subprocess.run(cmd, cwd=self.root, capture_output=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(p.returncode, 0, (p.stdout + p.stderr)[-1500:])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.blender = find_blender()
        self.cli = [self.blender, "--factory-startup", "--background", "--disable-autoexec",
                    "--python-exit-code", "1", "--python-expr", "import sys; sys.dont_write_bytecode=True"]

    def audit(self, *args):
        report = self.root / "report.json"
        self.run_cli(*self.cli, "--python", SCRIPTS / "audit_scene.py", "--", "--blend", "test.blend",
                     "--checks", "integrity", "--request", "test.request", "--out", report, *args)
        return json.loads(report.read_bytes())["checks"]["integrity"]

    def test_budget_counts(self):
        if not self.blender:
            self.skipTest("Requires Blender")
        self.run_cli(*self.cli, "--python-expr", "import bpy; bpy.ops.wm.save_as_mainfile(filepath='test.blend')")
        (self.root / "test.request").write_text(json.dumps({
            "entities": [{"entity_id": 11, "prefab_id": 10009001}], "lights": [{"id": 12}]}))
        for options, expected in [((), 2), (("--budget-scope", "entities"), 1)]:
            result = self.audit("--no-plugin", "--budget", "1", *options)
            self.assertEqual(result["request_total_sum"], 2)
            self.assertEqual(result["budget_count"], expected)
            self.assertEqual(result["within_budget"], expected == 1)

    def test_addon_single_asset_reopen_audit_and_auto_export(self):
        library, host = find_miliastra_assets()
        if not self.blender or not host or not library or not (Path(library) / CATALOG_NAME).is_file():
            self.skipTest("Requires Blender and the Yuanxing add-on")
        self.run_cli(*self.cli, "--python-expr", f"""
import sys
sys.path.insert(0, {str(SCRIPTS)!r})
from scene_builder import MiliastraSceneBuilder, build_and_save
b = MiliastraSceneBuilder("Single block")
b.box("prop", "block", -1, 1, -0.5, 0.5, 0, 3, [0.3, 0.6, 0.8, 1])
build_and_save(b, blend_path="test.blend", request_path="test.request", asset_kind="prop", use_plugin=True)
""")
        self.assertEqual(self.audit()["roundtrip"]["status"], "verified")
        self.run_cli(sys.executable, "-B", SCRIPTS / "export_gia.py", "--blend", "test.blend",
                     "--plugin-extract", "--out", "reopened.gia")
        result = decode_gia_bytes((self.root / "reopened.gia").read_bytes())
        self.assertEqual(result["prefab_count"], 1)
        self.assertEqual(result["entities"][0]["name"], "Single block")
        self.assertEqual(result["entities"][1]["scale"], {"x": 2, "y": 3, "z": 1})
