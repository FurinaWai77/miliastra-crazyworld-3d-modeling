"""Check offline plan replay, failure isolation and destination guards."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

from test_edit_gil import BENCH, sample_gil
import gil_tools


class BatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.source = folder / "base.gil"
        self.source.write_bytes(sample_gil())
        self.target = folder / "new.gil"
        self.plan = folder / "plan.json"
        (folder / "bench.json").write_bytes(BENCH.read_bytes())
        self.steps = [{"tool": "native", "mode": "gil-place", "request": "bench.json",
                       "at": [[1, 0, 3, 45], [2, 0, 3, 45]]}]

    def apply(self, out=None, verify=None):
        self.plan.write_text(json.dumps({"steps": self.steps}), encoding="utf8")
        return gil_tools.run(SimpleNamespace(source=self.source, plan=self.plan, out=out,
                                             verify=verify, dry_run=not (out or verify)))

    def test_replay(self):
        uid, other = self.apply()["results"][0]["scene_ids"]
        self.steps.extend([{"tool": "native", "mode": "gil-delete", "entity_id": [uid]},
                           {"tool": "native", "mode": "gil-move", "entity_id": [other], "at": [[9, 1, 1, 90]]}])
        preview = self.apply()
        self.assertFalse(self.target.exists())
        self.assertEqual(preview["after"]["scene"], 1)
        self.assertEqual(preview["changed_sections"], [4, 5, 6, 27])
        self.assertEqual(self.apply(out=self.target), dict(preview, dry_run=False))
        self.assertEqual(self.apply(verify=self.target), dict(preview, dry_run=False))
        with self.assertRaises(FileExistsError):
            self.apply(out=self.target)
        self.target.write_bytes(sample_gil())
        with self.assertRaises(ValueError):
            self.apply(verify=self.target)
        self.assertEqual(self.source.read_bytes(), sample_gil())

    def test_later_failure(self):
        for bad in ({"tool": "native", "mode": "gil-delete"},
                    {"tool": "native", "mode": "gil-delete", "entity_id": [], "name": "Bench"},
                    {"tool": "native", "mode": "gil-delete", "name": "--help"},
                    {"tool": "native", "mode": "gil-delete", "out": str(self.source)},
                    {"tool": "editor_input"}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Step 2"):
                self.steps[1:] = [bad]
                self.apply(out=self.target)
            self.assertFalse(self.target.exists())
            self.assertEqual(self.source.read_bytes(), sample_gil())

    @unittest.skipUnless(all(os.getenv(key) for key in ("MILIASTRA_OPENGIL", "MILIASTRA_MCP",
                                                        "MILIASTRA_TEST_GIL")), "needs both GIL backends")
    def test_mixed_decorated_instances(self):
        raw = Path(os.environ["MILIASTRA_TEST_GIL"]).read_bytes()
        self.source.write_bytes(raw)
        self.steps[0]["at"] = [[1, 0, 3, 45]]
        first = self.apply()["results"][0]
        pid = first["prefab_id"]
        self.steps.append({"tool": "opengil", "command": "create-scene-prefab-instance",
                           "args": ["--prefab-id", str(pid), "--asset-id", "10005018"]})
        with self.assertRaisesRegex(ValueError, "gil-reuse"):
            self.apply(out=self.target)
        self.steps[1:] = [
            {"tool": "native", "mode": "gil-reuse", "prefab_id": pid, "at": [[9, 0, 0, 90]]},
            {"tool": "opengil", "command": "rename-prefab", "args": ["--prefab-id", str(pid), "--name", "Seat"]},
            {"tool": "scene_set_player_count", "args": {"max": 3}},
            {"tool": "native", "mode": "gil-delete", "entity_id": first["scene_ids"]}]
        preview = self.apply()
        self.assertEqual(preview["after"]["scene_decorations"], 3)
        self.assertEqual(preview["after"]["template_decorations"], 3)
        self.assertEqual(preview["results"][3]["players"]["max"], 3)
        for opts in ({"out": self.target}, {"verify": self.target}):
            self.assertEqual(self.apply(**opts)["output_sha256"], preview["output_sha256"])
        self.assertEqual(self.source.read_bytes(), raw)

    def test_destination(self):
        for target in (self.source, self.plan, self.target.with_suffix(".txt")):
            with self.assertRaises(ValueError):
                self.apply(out=target)
