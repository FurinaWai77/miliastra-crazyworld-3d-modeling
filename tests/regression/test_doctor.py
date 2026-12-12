"""Cold-start checks against real executables and on-disk catalogs."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from doctor import CATALOG_NAME, find_blender, probe_blender_version


class ColdStartTests(unittest.TestCase):
    def test_portable_install_catalog_file_and_path_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "素材 空间"
            versions = root / "YuanxingTools" / "blender" / "versions"
            for version, pid in (("1.9.0", 101), ("1.10.0", 102)):
                build = versions / version / "build"
                lib = build / "libraries" / "2" / "library"
                lib.mkdir(parents=True)
                (lib / CATALOG_NAME).write_text(json.dumps({"prefabs": [{"prefab_id": pid}]}), encoding="utf-8")
                (build / "resources/host/miliastra_ugc").mkdir(parents=True)
            cmd = [sys.executable, "-B", str(SCRIPTS / "search_prefabs.py"), "--json"]
            env = dict(os.environ, PYTHONIOENCODING="utf-8", MILIASTRA_ASSET_LIBRARY_ROOT=str(root))
            env.pop("MILIASTRA_HOST_DIR", None)
            for arg in ([], ["--library", str(versions)], ["--library", str(lib / CATALOG_NAME)]):
                data = json.loads(subprocess.check_output(cmd + arg, env=env))
                self.assertEqual(data["results"][0]["prefab_id"], 102)
            old = versions / "1.9.0/build/libraries/2/library"
            check = [sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--skip-blender-probe", "--json"]
            report = json.loads(subprocess.check_output(check + ["--library", str(old)], env=env))
            self.assertEqual(report["prefab_catalog"]["source"], "--library")
            self.assertEqual(Path(report["miliastra_ugc"]["host_dir"]), (versions / "1.9.0/build/resources/host").resolve())
            self.assertIn("prefab-search", report["available_routes"])
            missing = ["--library", str(root / "absent")]
            rejected = subprocess.run(cmd + missing, env=env, capture_output=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn(b"not bundled", rejected.stderr)
            report = json.loads(subprocess.check_output(check + missing, env=env))
            self.assertEqual(report["prefab_catalog"]["status"], "missing")
            self.assertNotIn("prefab-search", report["available_routes"])
            self.assertIn("static-gia", report["available_routes"])

    def test_default_layout_and_unusable_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            lib = home / "YuanxingTools/YuanxingTools/blender/versions/2.0/build/libraries/0/library"
            lib.mkdir(parents=True)
            env = dict(os.environ, HOME=tmp, USERPROFILE=tmp, PYTHONIOENCODING="utf-8")
            env.pop("MILIASTRA_ASSET_LIBRARY_ROOT", None)
            cmd = [sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--skip-blender-probe", "--json"]
            for content in ('{"prefabs":[]}', '{"prefabs":[{}]}', 'bad JSON'):
                (lib / CATALOG_NAME).write_text(content, encoding="utf-8")
                report = json.loads(subprocess.check_output(cmd, env=env))
                self.assertEqual(report["prefab_catalog"]["source"], "auto")
                self.assertEqual(Path(report["prefab_catalog"]["library_root"]), lib.resolve())
                self.assertEqual(report["prefab_catalog"]["status"], "found")
                self.assertTrue(report["prefab_catalog"]["error"])
                self.assertNotIn("prefab-search", report["available_routes"])

    def test_starter_export_with_only_standard_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, PATH="", PYTHONIOENCODING="utf-8", MILIASTRA_ASSET_LIBRARY_ROOT=tmp)
            source = SCRIPTS.parent / "examples/no-install/bench.json"
            target = Path(tmp) / "bench.gia"
            cmd = [sys.executable, "-S", "-B", str(SCRIPTS / "export_gia.py")]
            subprocess.run(cmd + ["--components", str(source), "--out", str(target)], env=env,
                           capture_output=True, check=True)
            data = json.loads(subprocess.check_output(cmd + ["--verify", str(target), "--compare", str(source)], env=env))
            verification = data["verification"]
            self.assertTrue(verification["passed"])
            self.assertTrue(verification["compared_input"])
            self.assertEqual(verification["entity_count"], 3)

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

        missing = str(Path(tmp) / "missing-library")
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "smoke_test.py"), "--json",
                                 "--mode", "blender-ugc", "--blender", blender, "--library", missing],
                                capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn(missing, json.loads(result.stdout)["errors"][0])


if __name__ == "__main__":
    unittest.main()
