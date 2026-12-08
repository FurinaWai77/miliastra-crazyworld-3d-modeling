"""Cold-start checks against real executables and on-disk catalogs."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from doctor import find_blender, probe_blender_version


class ColdStartTests(unittest.TestCase):
    def test_python_executable_and_catalog_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            catalog = {"prefabs": [{"prefab_id": "123", "display": {
                "file": "unsynced.blend", "root_name": "lantern", "precision": "unverified"
            }}]}
            (Path(tmp) / "official_prefab_blender_library.json").write_text(json.dumps(catalog), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--json",
                                     "--blender", sys.executable, "--library", tmp],
                                    check=True, capture_output=True)
        report = json.loads(result.stdout)
        self.assertEqual(report["blender"]["status"], "found")
        self.assertEqual(report["prefab_catalog"]["status"], "loadable")
        self.assertEqual(report["native_meshes"]["status"], "missing")
        self.assertEqual(report["native_meshes"]["referenced_files"], 1)
        self.assertEqual(report["native_meshes"]["present_files"], 0)
        self.assertFalse(any(route.startswith("blender-") for route in report["available_routes"]))

    def test_auto_uses_plugin_free_blender_with_catalog(self):
        blender = find_blender()
        if not blender or probe_blender_version(blender)[0] != "verified":
            self.skipTest("Requires Blender 4.x/5.x")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "official_prefab_blender_library.json").write_text('{"prefabs":[]}', encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "smoke_test.py"), "--json",
                                     "--mode", "auto", "--blender", blender, "--library", tmp],
                                    check=True, capture_output=True)
        report = json.loads(result.stdout)
        self.assertEqual(report["mode"], "blender-basic")
        self.assertTrue(report["passed"])
        self.assertTrue(report["checks"]["local_gia_wire_ok"])
        self.assertTrue(report["checks"]["grouped_compatibility_ok"])
        self.assertNotIn("miliastra_ugc_loaded", report["checks"])

    def test_ugc_smoke_rejects_empty_prefab_catalog(self):
        blender = find_blender()
        if not blender or probe_blender_version(blender)[0] != "verified":
            self.skipTest("Requires Blender 4.x/5.x")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "official_prefab_blender_library.json").write_text('{"prefabs":[]}', encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "smoke_test.py"), "--json",
                                     "--mode", "blender-ugc", "--blender", blender, "--library", tmp],
                                    capture_output=True)
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertFalse(report["passed"])
        self.assertIn("non-empty 'prefabs' list", report["errors"][0])


if __name__ == "__main__":
    unittest.main()
