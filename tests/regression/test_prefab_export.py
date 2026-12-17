"""Exercise real prefab bytes, including the distinction between a prefab and a placed entity."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import export_gia as gia


def asset(n, kind="building"):
    return {"name": "钟楼", "asset_kind": kind, "components": [
        {"shape": "cube", "name": f"part{i}", "position": [i, .125, 1],
         "rotation": [0, 10, 0], "scale": [.25, 2, 1], "color": "#CB8091",
         "enable_collision": i % 2, "enable_climb": False} for i in range(n)]}


class PrefabExportTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = Path(d.name) / "asset.gia"

    def test_single_prefab_wire_and_links(self):
        doc = asset(2)
        r = gia.export_request_to_gia(doc, self.out)
        self.assertEqual(r["backend"], "prefab")
        data = self.out.read_bytes()
        top = gia.parse_wire(data[20:-4])
        roots = [gia.parse_wire(f.value) for f in top if f.number == 1]
        self.assertEqual(len(roots), 1)
        root = roots[0]
        self.assertEqual(gia._first_varint(root, 5), 1)
        self.assertIsNone(gia._first_bytes(root, 12))
        meta = gia.parse_wire(gia._first_bytes(root, 1))
        self.assertEqual(gia._first_varint(meta, 3), 1)
        core = gia.parse_wire(gia._first_bytes(gia.parse_wire(gia._first_bytes(root, 11)), 1))
        self.assertEqual(gia._first_varint(core, 2), 10005018)
        self.assertEqual(gia._first_varint(core, 10), 1)
        decoded = gia.decode_gia_bytes(data)
        host, a, b = decoded["entities"]
        self.assertEqual(host["name"], "钟楼")
        self.assertTrue(host["unit"]["is_static"])
        self.assertEqual(decoded["parent_ref_links"][host["entity_id"]], [a["entity_id"], b["entity_id"]])
        self.assertEqual(a["gia_parent_id"], host["entity_id"])
        self.assertFalse(a["collision"]["is_active"])
        self.assertTrue(b["collision"]["is_active"])
        parts, _ = gia.normalize_input_document(doc)
        self.assertTrue(gia.verify_gia_against_input(parts, data, prefab_name=doc["name"])["passed"])
        self.assertFalse(gia.verify_gia_against_input(parts, data, prefab_name="改名")["passed"])
        parts[0]["position"]["x"] += .5
        self.assertFalse(gia.verify_gia_against_input(parts, data, prefab_name=doc["name"])["passed"])
        # Corrupt one actual child owner, preserving all frame and varint lengths.
        bad = data.replace(b"\xb0\x1f\x81\x80\x80\x82\x04", b"\xb0\x1f\x82\x80\x80\x82\x04", 1)
        with self.assertRaises(gia.WireError):
            gia.decode_gia_bytes(bad)

    def test_limits(self):
        for n, kind, backend, primary, decorations in [
            (1, "prop", "prefab", 1, 1), (999, "single", "prefab", 1, 999),
            (1000, "building", "static", 1000, 0), (2, "scene", "static", 2, 0),
        ]:
            with self.subTest(n=n):
                doc = asset(n, kind)
                r = gia.export_request_to_gia(doc, self.out)
                self.assertEqual(r["backend"], backend)
                v = r["verification"]
                self.assertTrue(v["passed"])
                self.assertEqual((v["primary_count"], v["decoration_count"]), (primary, decorations))
                if n == 1000:
                    self.assertTrue(r["warnings"])
                if n == 999:
                    parts, _ = gia.normalize_input_document(doc)
                    self.assertTrue(gia.verify_gia_against_input(
                        parts, self.out.read_bytes(), prefab_name=doc["name"])["passed"])

    def test_explicit_and_invalid(self):
        doc = asset(2)
        for backend in ("static", "grouped"):
            r = gia.export_request_to_gia(doc, self.out, backend=backend)
            self.assertEqual(r["backend"], backend)
            self.assertEqual(gia.decode_gia_bytes(self.out.read_bytes())["prefab_count"], 0)
        original = self.out.read_bytes()
        for invalid in [asset(0), asset(1000), dict(asset(1), environments=[{}]),
                        {"components": [{"shape": "cube", "static": False}]},
                        {"entities": [{"prefab_id": 10005018}]},
                        {"entities": [{"prefab_id": 10009001, "variant": 1}]}]:
            with self.assertRaises(ValueError):
                gia.export_request_to_gia(invalid, self.out, backend="prefab")
            self.assertEqual(original, self.out.read_bytes())

    def test_cli_requires_real_prefab(self):
        doc = asset(3, "scene")
        src = self.out.with_suffix(".json")
        src.write_text(json.dumps(doc), encoding="utf8")
        cmd = [sys.executable, "-B", str(SCRIPTS / "export_gia.py")]
        verify = cmd + ["--backend", "prefab", "--verify", str(self.out), "--compare", str(src)]
        for kind, ok in [("scene", False), ("single", True)]:
            subprocess.run(cmd + ["--components", str(src), "--asset-kind", kind, "--out", str(self.out)],
                           capture_output=True, check=True)
            result = subprocess.run(verify, capture_output=True)
            self.assertEqual(result.returncode == 0, ok, result.stderr)
            check_static = cmd + ["--backend", "static", "--verify", str(self.out), "--compare", str(src)]
            result = subprocess.run(check_static, capture_output=True)
            self.assertEqual(result.returncode == 0, not ok, result.stderr)


if __name__ == "__main__":
    unittest.main()
