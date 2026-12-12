"""Real catalog search CLI and fixed-camera diagnostics."""

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))


class ArtToolsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_shortlist_preserves_size_provenance_and_generic_search(self):
        catalog = self.root / "catalog.json"
        bounds = self.root / "bounds.json"
        catalog.write_text(json.dumps({"prefabs": [
            {"prefab_id": pid, "name": "stone", "display": {"bounds": {"min": [0, 0, 0], "max": [4, 2, 1]}}}
            for pid in (20001307, 20003086, 20003303, 42)
        ]}), encoding="utf-8")
        measurement = {"size": [5, 5, 0.4], "pivot": "center", "measurement_backend": "native"}
        bounds.write_text(json.dumps({"20001307": measurement}), encoding="utf-8")
        cmd = [sys.executable, "-B", str(SCRIPTS / "search_prefabs.py"), "--catalog", str(catalog), "--json"]
        self.assertEqual(json.loads(subprocess.check_output(cmd))["total_matches"], 4)
        data = json.loads(subprocess.check_output(cmd + ["--art-role", "threshold", "--bounds", str(bounds)]))
        self.assertEqual([r["prefab_id"] for r in data["results"]], [20001307, 20003086])
        first, last = data["results"]
        self.assertEqual(first["size_xyz"], [4, 2, 1])
        self.assertEqual(first["measurement"], measurement)
        self.assertIn("frame", last["suggested_roles"])
        self.assertIsNone(last["measurement"])

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for comparison sheets")
    def test_comparison_checks_framing_light_and_file_identity(self):
        from PIL import Image
        from compare_vistas import compare

        def render(folder, color):
            folder.mkdir()
            path = folder / "vista_gate.png"
            Image.new("RGB", (160, 90), color).save(path)
            record = {"kind": "vista", "name": "gate", "location": [0, -4, 1], "target": [0, 0, 1],
                      "lens": 35, "file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "cutaway": [], "hide_backdrop": False, "scale_mannequin": False}
            return {"version": 1, "settings": {"resolution": [160, 90], "lighting": "day", "exposure": 0},
                    "views": [record]}

        a, b = self.root / "a", self.root / "b"
        out = self.root / "study.png"
        filename = "render_manifest.json"
        (a / filename).write_bytes(json.dumps(render(a, "red")).encode())
        change = render(b, "blue")
        (b / filename).write_bytes(json.dumps(change).encode())
        for source in (a, b):
            with self.assertRaisesRegex(ValueError, "source render"):
                compare(a, b, "gate", source / "vista_gate.png")
        result = compare(a, b, "gate", out, crop=[10, 10, 50, 40])
        self.assertEqual(result["visual_review"], "pending")
        with Image.open(out) as sheet:
            self.assertEqual(sheet.getpixel((20, 50)), (255, 0, 0))
            self.assertEqual(sheet.getpixel((200, 50)), (0, 0, 255))
            self.assertEqual(len(set(sheet.getpixel((20, 170)))), 1)
        with self.assertRaisesRegex(ValueError, "found 0"):
            compare(a, b, "entry", out)
        with self.assertRaisesRegex(ValueError, "crop"):
            compare(a, b, "gate", out, crop=[150, 60, 20, 20])
        change["settings"]["lighting"] = "night"
        (b / filename).write_bytes(json.dumps(change).encode())
        with self.assertRaisesRegex(ValueError, "lighting"):
            compare(a, b, "gate", out)
        compare(a, b, "gate", out, lighting_study=True)
        change["views"][0]["lens"] = 42
        change["settings"]["exposure"] = 1
        (b / filename).write_bytes(json.dumps(change).encode())
        with self.assertRaisesRegex(ValueError, "lens.*exposure"):
            compare(a, b, "gate", out, lighting_study=True)
        (b / "vista_gate.png").write_bytes((a / "vista_gate.png").read_bytes())
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            compare(a, b, "gate", out)


if __name__ == "__main__":
    unittest.main()
