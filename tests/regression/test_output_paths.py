"""Reject destructive output paths before Blender touches any input."""
from contextlib import redirect_stderr
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from audit_scene import parse_args
from doctor import find_blender
from output_paths import validate_art_outputs, validate_outputs


class OutputPathsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_audit_protects_sidecars_and_explicit_exemptions(self):
        request = self.root / "input.json"
        rules = self.root / "rules.json"
        for output in (request, rules, f"{request}.expected_float.json", f"{request}.vistas.json"):
            with self.subTest(output=output), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parse_args(["--blend", "demo.blend", "--request", str(request),
                            "--expected-float", f"lamp, @{rules}", "--out", str(output)])

    def test_hard_links_and_output_collisions(self):
        original, alias = self.root / "data.json", self.root / "alias.json"
        original.write_bytes(b"{}")
        alias.hardlink_to(original)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            validate_outputs([original], [(alias, (".json",))])
        with self.assertRaisesRegex(ValueError, "conflicts"):
            validate_outputs([], [(p, (".json",)) for p in (original, alias)])
        with self.assertRaisesRegex(ValueError, "conflicts"):
            validate_art_outputs([self.root / "test.geometry.json"], self.root, "test", "geometry")
        validate_outputs([original], [(self.root / "other.JSON", (".json",))])

    def test_blender_refuses_to_overwrite_project_or_cameras(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Blender required")
        blend = self.root / "demo.blend"
        cli = [blender, "--factory-startup", "-b", "--disable-autoexec", "--python-exit-code", "1"]
        subprocess.run([*cli, "--python-expr", f"import bpy; bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})"],
                       check=True, capture_output=True)
        before = blend.read_bytes()
        cameras = self.root / "render_manifest.json"
        cameras.write_bytes(b"[]")
        html = self.root / "preview.html"
        html.write_bytes(b"previous preview")
        glb = html.with_suffix(".glb")
        glb.hardlink_to(blend)
        for script, args in (
            ("audit_scene", ["--out", blend, "--checks", "grounding", "--no-plugin", "--require-complete"]),
            ("export_webgl_preview", ["--out", blend]),
            ("export_webgl_preview", ["--out", html, "--glb-out", glb]),
            ("export_webgl_preview", ["--out", html, "--no-embed"]),
            ("render_preview", ["--out-dir", self.root, "--cameras", cameras]),
        ):
            with self.subTest(script=script, args=args):
                result = subprocess.run([*cli, "-P", SCRIPTS / f"{script}.py", "--", "--blend", blend, *args],
                                        capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stdout + result.stderr, b"Expected output ending|Output conflicts")
                self.assertEqual(blend.read_bytes(), before)
                self.assertEqual(cameras.read_bytes(), b"[]")
                self.assertEqual(html.read_bytes(), b"previous preview")
