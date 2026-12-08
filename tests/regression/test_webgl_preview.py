"""Exercise the offline HTML and glTF material output with Blender."""
import base64
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from doctor import find_blender


class WebGLPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        blender = find_blender()
        if not blender:
            raise unittest.SkipTest("Blender is required for WebGL export")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.blend = cls.root / "scene.blend"
        request = cls.root / "scene.request"
        entities = [
            {"entity_id": i, "appearance": {"custom_color_enabled": True,
             "color_rgb": 0x8899FF, "opacity": opacity}}
            for i, opacity in enumerate([55, 82, 100], start=1)
        ]
        entities[1]["appearance"].update(custom_material_enabled=True, fill_material=6710)
        request.write_text(json.dumps({"entities": entities}), encoding="utf-8")
        setup = (
            "import bpy\n"
            "bpy.ops.object.select_all(action='SELECT')\n"
            "bpy.ops.object.delete()\n"
            "for i in range(1, 4):\n"
            "    bpy.ops.mesh.primitive_cube_add(location=(i * 3, 0, 100))\n"
            "    bpy.context.object['gil_entity_id'] = i\n"
            "    bpy.context.object.name = f'Visible {i}'\n"
            "bpy.ops.mesh.primitive_cube_add(location=(60, 0, 0))\n"
            "bpy.context.object.name = 'Viewport-only helper'\n"
            "bpy.context.object.hide_render = True\n"
            "bpy.ops.mesh.primitive_cube_add(location=(-60, 0, 0))\n"
            "bpy.context.object.name = 'Viewport-hidden helper'\n"
            "bpy.context.object.hide_viewport = True\n"
            "source = bpy.data.collections.new('Instance source')\n"
            "bpy.ops.mesh.primitive_cube_add()\n"
            "obj = bpy.context.object\n"
            "obj.name = 'Instanced geometry'\n"
            "for coll in obj.users_collection:\n"
            "    coll.objects.unlink(obj)\n"
            "source.objects.link(obj)\n"
            "for name, x, hidden in [('Visible instance', 6, False), ('Hidden instance', 120, True)]:\n"
            "    instance = bpy.data.objects.new(name, None)\n"
            "    instance.instance_type = 'COLLECTION'\n"
            "    instance.instance_collection = source\n"
            "    instance.location = (x, 0, 100)\n"
            "    instance.hide_render = hidden\n"
            "    bpy.context.scene.collection.objects.link(instance)\n"
            f"bpy.ops.wm.save_as_mainfile(filepath={str(cls.blend)!r})"
        )
        cli = [blender, "--factory-startup", "--background", "--disable-autoexec",
               "--python-exit-code", "1", "--python-expr", "import sys; sys.dont_write_bytecode = True"]
        subprocess.run([*cli, "--python-expr", setup], capture_output=True, check=True)
        export = [*cli, "--python", str(SCRIPTS / "export_webgl_preview.py"), "--",
                  "--blend", str(cls.blend), "--request", str(request)]
        cls.embedded = cls.root / "embedded.html"
        cls.sidecar = cls.root / "model #1.html"
        for path, extras in [(cls.embedded, []), (cls.sidecar, ["--no-embed"])]:
            subprocess.run([*export, "--out", str(path), *extras], capture_output=True, check=True)

    def test_embedded_and_sidecar_materials(self):
        html = self.embedded.read_text(encoding="utf-8")
        glb = base64.b64decode(re.search(r'const GLB_BASE64 = "([^"]+)"', html)[1])
        length = struct.unpack_from("<I", glb, 12)[0]
        document = json.loads(glb[20:20 + length])
        self.assertCountEqual([n["name"] for n in document["nodes"] if "mesh" in n],
                              ["Visible 1", "Visible 2", "Visible 3", "Instanced geometry"])
        materials = document["materials"]
        self.assertIn("尺寸：8.0 × 2.0 × 2.0 m", html)
        self.assertIn("程序填充材质以纯色近似显示", html)
        alpha_modes = sorted((round(m["pbrMetallicRoughness"]["baseColorFactor"][3], 2),
                              m.get("alphaMode", "OPAQUE")) for m in materials)
        self.assertEqual(alpha_modes, [(0.55, "BLEND"), (0.82, "BLEND"), (1, "OPAQUE")])
        self.assertIn("Permission is hereby granted", html)
        self.assertNotRegex(html, r'<script[^>]+src=')
        self.assertNotIn("https://cdn.jsdelivr.net", html)
        sidecar_html = self.sidecar.read_text(encoding="utf-8")
        self.assertIn('const GLB_URL = "model%20%231.glb"', sidecar_html)
        self.assertTrue(self.sidecar.with_suffix(".glb").is_file())

    @unittest.skipUnless(os.environ.get("WEBGL_TEST_BROWSER"), "Set WEBGL_TEST_BROWSER to Chromium or Edge")
    def test_elevated_bounds_in_offline_browser(self):
        # The page reports success only after the real loader and renderer have run.
        check = """<script>
        const timer = setInterval(() => {
          if (statusEl.style.display !== 'none') return;
          clearInterval(timer);
          let ok = boxCenter.y > 99;
          for (const mode of ['overview', 'eye', 'rear', 'top']) {
            document.querySelector('button[data-cam="' + mode + '"]').click();
            renderer.render(scene, camera);
            ok &&= renderer.info.render.triangles > 0;
            for (const x of [-0.5, 0.5]) for (const y of [-0.5, 0.5]) for (const z of [-0.5, 0.5]) {
              const p = new THREE.Vector3(x, y, z).multiply(boxSize).add(boxCenter).project(camera);
              ok &&= Math.abs(p.x) <= 1 && Math.abs(p.y) <= 1 && Math.abs(p.z) <= 1;
            }
          }
          document.body.dataset.previewResult = ok ? 'pass' : 'fail';
        }, 50);
        </script>"""
        probe = self.root / "browser-check.html"
        page = self.embedded.read_text(encoding="utf-8").replace("</body>", check + "</body>")
        probe.write_text(page, encoding="utf-8")
        command = [os.environ["WEBGL_TEST_BROWSER"], "--headless", "--no-first-run",
                   "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND",
                   "--proxy-server=http://127.0.0.1:1", "--enable-unsafe-swiftshader",
                   "--use-angle=swiftshader", "--virtual-time-budget=4000", "--dump-dom",
                   f"--user-data-dir={self.root / 'browser-profile'}", probe.as_uri()]
        result = subprocess.run(command, capture_output=True, timeout=60, check=True)
        self.assertTrue(b'data-preview-result="pass"' in result.stdout, "Offline camera check failed")


if __name__ == "__main__":
    unittest.main()
