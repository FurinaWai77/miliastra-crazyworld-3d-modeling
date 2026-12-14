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
        union = json.loads(subprocess.check_output(cmd + ["-q", "1307", "--query", "20003", "-q", "3303"]))
        self.assertEqual([r["prefab_id"] for r in union["results"]], [20001307, 20003086, 20003303])
        data = json.loads(subprocess.check_output(cmd + ["--art-role", "threshold", "--bounds", str(bounds)]))
        self.assertEqual([r["prefab_id"] for r in data["results"]], [20001307, 20003086])
        first, last = data["results"]
        self.assertEqual(first["size_xyz"], [4, 2, 1])
        self.assertEqual(first["measurement"], measurement)
        self.assertIn("frame", last["suggested_roles"])
        self.assertIsNone(last["measurement"])

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for review sheets")
    def test_review_batches_need_notes_and_reuse_identical_files(self):
        from PIL import Image

        out = self.root / "review"
        paths = [self.root / f"{i}.png" for i in range(10)]
        for i, path in enumerate(paths):
            Image.new("RGB", (500, 270), (i * 15, 100, 140)).save(path)
        duplicate = self.root / "copy.png"
        duplicate.write_bytes(paths[0].read_bytes())
        cmd = [sys.executable, "-B", str(SCRIPTS / "review_views.py"), *map(str, paths),
               str(duplicate), "--out", str(out)]
        first = json.loads(subprocess.check_output(cmd))
        self.assertEqual((first["images"], first["pending"]), (11, 10))
        self.assertEqual(len(first["files_in_order"]), 8)
        with Image.open(first["sheet"]) as sheet:
            self.assertEqual(sheet.size, (768, 960))
        self.assertFalse(Path(first["notes"]).exists())
        self.assertEqual(first, json.loads(subprocess.check_output(cmd)))
        for extra in (["--record", first["id"]], ["--record", "wrong", "--note", "seen"]):
            self.assertNotEqual(subprocess.run(cmd + extra, capture_output=True).returncode, 0)
        self.assertFalse(Path(first["notes"]).exists())
        ack = ["--record", first["id"], "--note", "Inspect the right edge of 04 at full size"]
        result = json.loads(subprocess.check_output(cmd + ack))
        self.assertEqual(result["pending"], 2)
        self.assertEqual(json.loads(subprocess.check_output(cmd))["files_in_order"], ["8.png", "9.png"])
        self.assertEqual(json.loads(Path(first["notes"]).read_bytes())[0]["note"], ack[-1])
        reuse = [sys.executable, "-B", str(SCRIPTS / "review_views.py"), str(duplicate), "--out", str(out)]
        self.assertNotIn("sheet", json.loads(subprocess.check_output(reuse)))
        self.assertEqual(duplicate.read_bytes(), paths[0].read_bytes())

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for review sheets")
    def test_review_rejects_changed_manifest_image_and_stale_sheet(self):
        from PIL import Image
        from review_views import review

        out = self.root / "review"
        path = self.root / "gate.png"
        Image.new("RGBA", (60, 90), "red").save(path)
        entry = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        (self.root / "render_manifest.json").write_text(json.dumps({"views": [entry]}), encoding="utf-8")
        first = review([self.root], out)
        Image.new("RGBA", (60, 90), "blue").save(path)
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            review([self.root], out)
        with self.assertRaisesRegex(ValueError, "pending sheet"):
            review([path], out, first["id"], "Old observation")
        self.assertNotEqual(first["id"], review([path], out)["id"])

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
