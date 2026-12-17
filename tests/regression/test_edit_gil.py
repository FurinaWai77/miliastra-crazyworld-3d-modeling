"""Exercise GIL editing through the CLI without a game installation or user save."""
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "examples/no-install/bench.json"
sys.path.insert(0, str(ROOT / "scripts"))
from offline_gia.vendor_sources.vendor.format_support.format_core.protobuf import wire as w


def sample_gil():
    tab = w.len_field(3, w.rebuild_message([w.varint_field(3, 2)]))
    categories = [w.len_field(1, w.rebuild_message([w.varint_field(1, kind), tab]))
                  for kind in (3, 7)]
    payload = w.rebuild_message([
        w.len_field(4, b""), w.len_field(5, b""), w.len_field(6, w.rebuild_message(categories)),
        w.len_field(8, b""), w.len_field(27, b""), w.len_field(43, b"7.0.0"),
        w.len_field(999, b"keep me"),
    ])
    return struct.pack(">5I", len(payload) + 20, 1, 806, 2, len(payload)) + payload + struct.pack(">I", 0x679)


def values(data, *path):
    nodes = [data]
    for number in path:
        nodes = [f.value for node in nodes for f in w.parse_fields(node) if f.number == number]
    return nodes


def one(data, *path):
    value, = values(data, *path)
    return value


def links(record, field):
    component, = [slot for slot in values(record, field) if one(slot, 1) == 40]
    return one(component, 50)


def pose(record):
    transform, = [slot for slot in values(record, 6) if one(slot, 1) == 1]
    return tuple(struct.unpack("<f", one(transform, 11, vector, axis))[0]
                 for vector, axis in ((1, 1), (1, 2), (1, 3), (2, 2)))


class GilTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source.gil"
        self.source.write_bytes(sample_gil())
        self.out = self.root / "edited.gil"

    def cli(self, mode, *args, source=None, request=BENCH, ok=True):
        source = source or self.source
        before = source.read_bytes()
        geometry = ["--request", request] if request else []
        result = subprocess.run(
            [sys.executable, "-B", ROOT / "scripts/edit_gil.py", "--source", source,
             *geometry, "--mode", mode, *args],
            cwd=self.root, capture_output=True,
        )
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_reject_invalid_prefab_ids_before_preview_or_write(self):
        request = self.root / "invalid.json"
        for value in (True, 0, 1.5, 2**32):
            with self.subTest(value=value):
                request.write_text(json.dumps({"components": [{"prefab_id": value}]}), encoding="utf-8")
                self.cli("gil-prefab", "--dry-run", request=request, ok=False)
        self.cli("gil-place", "--at", "1", "2", "3", "90", "--out", self.out, request=request, ok=False)
        self.assertFalse(self.out.exists())

    def test_prefab_then_place_twice(self):
        self.cli("gil-prefab", "--out", self.out)
        first = self.out.read_bytes()[20:-4]
        self.assertEqual(values(first, 5, 1) + values(first, 27, 2), [])
        self.assertEqual(len(values(first, 4, 1)), 1)
        self.assertEqual(len(values(first, 27, 1)), 3)

        placed = self.root / "placed.gil"
        poses = ("--at", "1", "2", "3", "90", "--at", "-4", "5", "6", "0")
        self.cli("gil-place", *poses, "--out", placed, source=self.out)
        self.cli("gil-place", *poses, "--verify", placed, source=self.out)
        data = placed.read_bytes()[20:-4]
        for path in ((4, 1), (27, 1)):
            old = values(first, *path)
            self.assertEqual(values(data, *path)[:len(old)], old)
        for field in (8, 43, 999):
            self.assertEqual(one(data, field), one(sample_gil()[20:-4], field))

        prefabs, instances = values(data, 4, 1), values(data, 5, 1)
        self.assertEqual((len(prefabs), len(instances)), (2, 2))
        self.assertEqual(list(map(pose, instances)), [(1, 2, 3, 90), (-4, 5, 6, 0)])
        self.assertEqual(len({one(x, 1) for x in prefabs + instances}), 4)
        parts = values(data, 27, 1) + values(data, 27, 2)
        self.assertEqual(len(parts), 12)
        self.assertEqual(len({one(x, 1) for x in parts}), 12)
        for owner in prefabs + instances:
            children = [p for p in parts if one(links(p, 4), 502) == one(owner, 1)]
            self.assertEqual(len(children), 3)
            packed = one(links(owner, 6 if owner in prefabs else 5), 501)
            self.assertEqual(w.decode_packed_varints(packed), [one(p, 1) for p in children])
        for instance in instances:
            self.assertEqual(one(instance, 2, 1), one(prefabs[-1], 1))
        self.assertEqual(values(data, 27, 2, 12, 1), values(data, 27, 1, 1)[-3:] * 2)

    def test_scene_and_verification(self):
        self.cli("gil-scene", "--dry-run")
        self.assertEqual(list(self.root.iterdir()), [self.source])
        self.cli("gil-scene", "--out", self.out)
        self.cli("gil-scene", "--verify", self.out)
        raw = self.out.read_bytes()
        data = raw[20:-4]
        self.assertEqual(len(set(values(data, 5, 1, 1))), 3)
        self.assertEqual((one(data, 4), one(data, 27)), (b"", b""))
        self.out.write_bytes(raw.replace(b"keep me", b"changed"))
        self.cli("gil-scene", "--verify", self.out, ok=False)

    def test_move_only_selected_entity(self):
        self.cli("gil-scene", "--out", self.out)
        objects = values(self.out.read_bytes()[20:-4], 5, 1)
        moved = self.root / "moved.gil"
        self.cli("gil-move", "--entity-id", str(one(objects[1], 1)), "--at", "4", "2", "1", "-30",
                 "--out", moved, source=self.out, request=None)
        updated = values(moved.read_bytes()[20:-4], 5, 1)
        self.assertEqual(updated[:1] + updated[2:], objects[:1] + objects[2:])
        self.assertEqual(one(updated[1], 1), one(objects[1], 1))
        self.assertEqual(pose(updated[1]), (4, 2, 1, -30))

    def test_gia_and_find(self):
        asset = self.root / "bench.gia"
        subprocess.run([sys.executable, "-B", ROOT / "scripts/export_gia.py", "--components", BENCH,
                        "--out", asset], check=True, capture_output=True)
        self.cli("gil-place", "--gia", asset, "--at", "3", "0", "1", "45", "--out", self.out, request=None)
        self.cli("gil-place", "--at", "3", "0", "1", "45", "--verify", self.out)
        result = subprocess.check_output([sys.executable, "-B", ROOT / "scripts/edit_gil.py",
                                          "--source", self.out, "--inspect", "--find", "长凳"],
                                         env={**os.environ, "PYTHONUTF8": "1"})
        match, = json.loads(result)["matches"]
        self.assertEqual(match["at"], [3, 0, 1, 45])
        self.assertTrue(match["static"])
        self.cli("gil-scene", "--gia", asset, "--dry-run", request=None, ok=False)

    def test_refuse_overwrite_and_invalid_input(self):
        self.cli("gil-prefab", "--out", self.source, ok=False)
        self.out.write_bytes(b"existing")
        self.cli("gil-prefab", "--out", self.out, ok=False)
        self.assertEqual(self.out.read_bytes(), b"existing")
        self.out.unlink()
        self.cli("gil-place", "--at", "nan", "0", "0", "0", "--out", self.out, ok=False)
        self.assertFalse(self.out.exists())
        request = self.root / "large.json"
        request.write_text(json.dumps({"components": [
            {"shape": "cube", "position": [i, 0, 0]} for i in range(1000)
        ]}), encoding="utf-8")
        self.cli("gil-prefab", "--out", self.out, request=request, ok=False)
        self.assertFalse(self.out.exists())
        self.source.write_bytes(sample_gil()[:-1])
        self.cli("gil-prefab", "--out", self.out, ok=False)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
