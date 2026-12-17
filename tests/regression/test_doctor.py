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
    def test_toolbox_custom_storage(self):
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp)
            setting = local / "Yuanxing/Tools/blender/storage-location.json"
            setting.parent.mkdir(parents=True)
            module = local / "custom/YuanxingTools/blender"
            lib = module / "versions/1.2.9/build/libraries/0/library"
            lib.mkdir(parents=True)
            (lib / CATALOG_NAME).write_text('{"prefabs":[{"prefab_id":20003871}]}')
            setting.write_text(json.dumps(str(module)), encoding="utf-8")
            env = dict(os.environ, LOCALAPPDATA=tmp, PYTHONIOENCODING="utf-8")
            env.pop("MILIASTRA_ASSET_LIBRARY_ROOT", None)
            cmd = [sys.executable, "-B", str(SCRIPTS / "search_prefabs.py"), "--json"]
            data = json.loads(subprocess.check_output(cmd, env=env))
            self.assertEqual(data["results"][0]["prefab_id"], 20003871)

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
            self.assertIn(b"ugc.seadp.cn/download", rejected.stderr)
            self.assertIn(b"XingGou", rejected.stderr)
            report = json.loads(subprocess.check_output(check + missing, env=env))
            self.assertEqual(report["prefab_catalog"]["status"], "missing")
            self.assertNotIn("prefab-search", report["available_routes"])
            self.assertIn("static-gia", report["available_routes"])

    def test_xinggou_full_library_filters_local_ids_and_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "星构 便携版"
            lib = root / "library"
            lib.mkdir(parents=True)
            template = dict(internal_name="tree", name="竹子", glb="assets/tree.glb", group="自然")
            catalog = lib / "inventory.json"
            rows = [dict(template, id="1001", internal_name="unbound"), dict(template, id=20002184),
                    dict(template, id=777), dict(template, id=888, internal_name="empty", glb=None)]
            catalog.write_text(json.dumps(rows), encoding="utf-8")
            stats = {"assets": [dict(internal_name="tree", dimensions_in_blender=[1, 2, 3])]}
            (lib / "master-verification.json").write_text(json.dumps(stats), encoding="utf-8")
            env = dict(os.environ, PYTHONIOENCODING="utf-8", MILIASTRA_ASSET_LIBRARY_ROOT=str(root))
            cmd = [sys.executable, "-B", str(SCRIPTS / "search_prefabs.py"), "--json"]
            for arg in ([], ["--library", str(lib)], ["--catalog", str(catalog)]):
                result = json.loads(subprocess.check_output(cmd + arg, env=env))
                self.assertEqual(result["total_matches"], 1)
                hit = result["results"][0]
                self.assertEqual(hit["prefab_id"], 20002184)
                self.assertEqual(hit["size_xyz"], [1, 2, 3])
                self.assertFalse(hit["mesh_file_present"])
            check = [sys.executable, "-B", str(SCRIPTS / "doctor.py"), "--json", "--skip-blender-probe"]
            report = json.loads(subprocess.check_output(check, env=env))
            self.assertEqual(report["prefab_catalog"]["provider"], "xinggou")
            self.assertEqual(report["native_meshes"]["status"], "missing")
            self.assertIn("prefab-search", report["available_routes"])
            self.assertNotIn("blender-ugc-prefab", report["available_routes"])
            catalog.write_text(json.dumps(rows[:1]), encoding="utf-8")
            rejected = subprocess.run(cmd, env=env, capture_output=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn(b"integer game template IDs", rejected.stderr)

    def test_xinggou_import_pivot_and_export(self):
        blender = find_blender()
        if not blender or probe_blender_version(blender)[0] != "verified":
            self.skipTest("Requires Blender 4.x/5.x")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "inventory.json").write_text(json.dumps([
                dict(id=20002184, internal_name="sample", name="Sample", glb="sample.glb")
            ]), encoding="utf-8")
            script = root / "fixture.py"
            script.write_text("""
import bpy, sys
from pathlib import Path
sys.path.insert(0, sys.argv[-1])
from scene_builder import MiliastraSceneBuilder, build_and_save
from bl_eval import bounds_of, entity_vertices
root = Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(location=(-2, -3, 1))
bpy.ops.export_scene.gltf(filepath=str(root / 'sample.glb'), export_format='GLB')
bpy.ops.wm.read_factory_settings(use_empty=True)
b = MiliastraSceneBuilder('fixture')
for x in (0, 10):
    b.add_entity('prop', 20002184, 'sample', x, 0, 0, 1, 1, 1)
result = build_and_save(b, blend_path=root/'scene.blend', request_path=root/'scene.request',
                        gia_path=root/'scene.gia')
assert result['native_asset_entities'] == 2 and result['gia_verified']
bpy.ops.wm.open_mainfile(filepath=str(root / 'scene.blend'))
assert len(bpy.context.scene.objects) == 2
vertices = entity_vertices()
assert len(vertices) == 2
print('MINIMA=' + str(sorted(tuple(round(c, 3) for c in bounds_of(v)[0]) for v in vertices.values())))
""", encoding="utf-8")
            result = subprocess.run(
                [blender, "--factory-startup", "--background", "--disable-autoexec", "--python-exit-code", "1",
                 "--python", str(script), "--", str(SCRIPTS)], timeout=90, capture_output=True,
                env=dict(os.environ, MILIASTRA_ASSET_LIBRARY_ROOT=tmp))
            self.assertEqual(result.returncode, 0, (result.stdout + result.stderr)[-1500:])
            self.assertIn(b"MINIMA=[(1.0, 2.0, 0.0), (11.0, 2.0, 0.0)]", result.stdout)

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
            self.assertEqual(verification["prefab_count"], 1)
            self.assertEqual(verification["primary_count"], 1)
            self.assertEqual(verification["decoration_count"], 3)
            self.assertEqual(verification["entity_count"], 4)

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
