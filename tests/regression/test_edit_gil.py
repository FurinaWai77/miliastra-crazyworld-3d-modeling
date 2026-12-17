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


def frame(payload):
    return struct.pack(">5I", len(payload) + 20, 1, 806, 2, len(payload)) + payload + struct.pack(">I", 0x679)


def sample_gil():
    tab = w.len_field(3, w.rebuild_message([w.varint_field(3, 2)]))
    categories = [w.len_field(1, w.rebuild_message([w.varint_field(1, kind), tab]))
                  for kind in (3, 7)]
    payload = w.rebuild_message([
        w.len_field(4, b""), w.len_field(5, b""), w.len_field(6, w.rebuild_message(categories)),
        w.len_field(8, b""), w.len_field(27, b""), w.len_field(43, b"7.0.0"),
        w.len_field(999, b"keep me"),
    ])
    return frame(payload)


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
            cwd=self.root, capture_output=True, env={**os.environ, "PYTHONUTF8": "1"},
        )
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        if ok:
            return json.loads(result.stdout)

    def delete(self, *args, ok=True):
        return self.cli("gil-delete", *args, source=self.out, request=None, ok=ok)

    def test_delete_entities_and_keep_other_tab_namespaces(self):
        self.cli("gil-scene", "--out", self.out)
        top = w.parse_fields(self.out.read_bytes()[20:-4])
        scene = values(w.rebuild_message(top), 5, 1)
        first, middle, last = [one(obj, 1) for obj in scene]
        # A different category can have the same numeric ID as a placed entity.
        ref = w.rebuild_message([w.varint_field(1, 200), w.varint_field(2, first)])
        tab = w.rebuild_message([w.varint_field(3, 2), w.len_field(5, ref)])
        other = w.rebuild_message([w.varint_field(1, 9), w.len_field(3, tab)])
        w.set_bytes(top, 6, w.first_bytes(top, 6) + w.rebuild_message([w.len_field(1, other)]))
        self.out.write_bytes(frame(w.rebuild_message(top)))

        output = self.root / "deleted.gil"
        targets = ("--entity-id", str(first), "--entity-id", str(last))
        plan = self.delete(*targets, "--dry-run")
        self.assertFalse(output.exists())
        self.assertEqual(plan["scene_ids"], [first, last])
        self.assertEqual([item["name"] for item in plan["removed"]], ["seat", "right_support"])
        self.assertEqual(plan["removed"][0]["decoration_ids"], [])
        saved = self.delete(*targets, "--out", output)
        self.assertEqual(saved["output_sha256"], plan["output_sha256"])
        self.assertEqual(saved["changed_sections"], [5, 6])
        self.delete(*targets, "--verify", output)
        raw = output.read_bytes()
        data = raw[20:-4]
        self.assertEqual(values(data, 5, 1), [scene[1]])
        categories = values(data, 6, 1)
        self.assertEqual(categories[-1], other)
        self.assertEqual(values(categories[0], 3, 5, 2), [middle])
        self.assertEqual(one(data, 999), b"keep me")
        self.delete(*targets, "--out", output, ok=False)
        self.assertEqual(output.read_bytes(), raw)
        output.write_bytes(raw.replace(b"keep me", b"changed"))
        self.delete(*targets, "--verify", output, ok=False)

    def test_delete_intersect_filters_and_cascade_only_owned_parts(self):
        self.cli("gil-place", "--at", "1", "2", "3", "90", "--at", "-4", "5", "6", "0",
                 "--out", self.out)
        before = self.out.read_bytes()[20:-4]
        first, second = values(before, 5, 1)
        pid = one(before, 4, 1, 1)
        both = [one(first, 1), one(second, 1)]
        self.assertEqual(self.delete("--name", "长凳", "--dry-run")["scene_ids"], both)
        self.assertEqual(self.delete("--prefab-id", str(pid), "--dry-run")["scene_ids"], both)
        output = self.root / "one-instance.gil"
        plan = self.delete("--name-prefix", "长凳", "--prefab-id", str(pid),
                           "--bounds", "0", "1", "2", "2", "3", "4", "--out", output)
        self.assertEqual(plan["scene_ids"], both[:1])
        self.assertEqual(plan["changed_sections"], [5, 6, 27])
        removed, = plan["removed"]
        self.assertEqual(removed["id"], both[0])
        self.assertEqual(removed["at"], [1, 2, 3, 90])
        self.assertEqual(removed["prefab_id"], pid)
        self.assertEqual(removed["decoration_ids"], w.decode_packed_varints(one(links(first, 5), 501)))
        after = output.read_bytes()[20:-4]
        self.assertEqual(values(after, 5, 1), [second])
        self.assertEqual(one(after, 4), one(before, 4))
        self.assertEqual(values(after, 27, 1), values(before, 27, 1))
        self.assertEqual(values(after, 27, 2), values(before, 27, 2)[3:])
        self.assertEqual(values(after, 6, 1, 3, 5, 2), [pid, both[1], pid])

    def test_reuse_equals_direct_placement(self):
        library = self.root / "lib.gil"
        prefab = self.cli("gil-prefab", "--out", library)["prefab_id"]
        poses = ["--at", "4", "1", "2", "30", "--at", "2", "0", "3", "-15"]
        direct = self.root / "direct.gil"
        self.cli("gil-place", *poses, "--out", direct)
        plan = self.cli("gil-reuse", "--prefab-id", str(prefab), *poses, "--out", self.out,
                        source=library, request=None)
        self.assertEqual(direct.read_bytes(), self.out.read_bytes())
        self.assertEqual(plan["after"]["scene_decorations"], 6)
        result = self.delete("--entity-id", str(plan["scene_ids"][0]), "--dry-run")
        self.assertEqual(result["after"]["scene_decorations"], 3)

    def test_delete_reject_invalid_or_empty_selection(self):
        self.cli("gil-scene", "--out", self.out)
        first = str(values(self.out.read_bytes()[20:-4], 5, 1, 1)[0])
        target = self.root / "unexpected.gil"
        for args in [(), ("--name", ""), ("--name", "sea"), ("--name-prefix", "s"),
                     ("--name-prefix", "  "), ("--name", "seat", "--prefab-id", "10009002"),
                     ("--entity-id", first, "--entity-id", "99999999"),
                     ("--bounds", "1", "0", "0", "-1", "2", "3"),
                     ("--bounds", "nan", "0", "0", "1", "2", "3"),
                     ("--name", "seat", "--at", "1", "2", "3", "4"),
                     ("--name", "seat", "--request", BENCH)]:
            with self.subTest(args=args):
                self.delete(*args, "--out", target, ok=False)
                self.assertFalse(target.exists())
        self.cli("gil-scene", "--name", "seat", "--dry-run", ok=False)

    def test_delete_reject_built_in_dynamic_and_damaged_ownership(self):
        self.cli("gil-scene", "--out", self.out)
        raw = self.out.read_bytes()
        first = values(raw[20:-4], 5, 1)[0]
        target = self.root / "unsafe.gil"
        original_id = w.encode_varint(one(first, 1))
        self.assertEqual(raw.count(original_id), 2)
        self.out.write_bytes(raw.replace(original_id, w.encode_varint(1086324737)))
        self.delete("--name", "seat", "--out", target, ok=False)
        top = w.parse_fields(raw[20:-4])
        w.set_bytes(top, 6, one(sample_gil()[20:-4], 6))
        self.out.write_bytes(frame(w.rebuild_message(top)))
        self.delete("--name", "seat", "--out", target, ok=False)
        props, = [s for s in values(first, 5) if one(s, 1) == 1]
        fields = w.parse_fields(one(props, 11))
        w.set_varint(fields, 2, 0)
        self.out.write_bytes(raw.replace(one(props, 11), w.rebuild_message(fields)))
        self.delete("--name", "seat", "--out", target, ok=False)
        self.out.unlink()
        self.cli("gil-place", "--at", "1", "2", "3", "90", "--out", self.out)
        raw = self.out.read_bytes()
        owner = one(raw[20:-4], 5, 1, 1)
        old = w.rebuild_message([w.varint_field(502, owner)])
        wrong = w.rebuild_message([w.varint_field(502, owner + 1)])
        self.assertIn(old, raw)
        self.out.write_bytes(raw.replace(old, wrong, 1))
        self.delete("--entity-id", str(owner), "--out", target, ok=False)
        self.assertFalse(target.exists())

    def test_delete_reject_surviving_references_and_wrong_child_template(self):
        self.cli("gil-place", "--at", "1", "2", "3", "90", "--out", self.out)
        original = self.out.read_bytes()[20:-4]
        owner = one(original, 5, 1, 1)
        child = values(original, 27, 2, 1)[0]
        target = self.root / "referenced.gil"
        for uid in (owner, child):
            with self.subTest(surviving_reference=uid):
                top = w.parse_fields(original)
                w.set_bytes(top, 999, w.rebuild_message([w.varint_field(7, uid)]))
                self.out.write_bytes(frame(w.rebuild_message(top)))
                self.delete("--entity-id", str(owner), "--out", target, ok=False)
                self.assertFalse(target.exists())
        parts = w.parse_fields(one(original, 27))
        instances = [part for part in parts if part.number == 2]
        first = w.parse_fields(instances[0].value)
        w.set_bytes(first, 12, one(instances[1].value, 12))
        top = w.parse_fields(original)
        parts[parts.index(instances[0])] = w.len_field(2, w.rebuild_message(first))
        w.set_bytes(top, 27, w.rebuild_message(parts))
        self.out.write_bytes(frame(w.rebuild_message(top)))
        self.delete("--entity-id", str(owner), "--out", target, ok=False)
        self.assertFalse(target.exists())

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
