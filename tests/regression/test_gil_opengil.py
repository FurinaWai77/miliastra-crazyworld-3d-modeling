"""Offline adapter checks. Set both environment variables for the upstream fixture."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import gil_opengil as adapter


def step(command, *args):
    return dict(tool="opengil", command=command, args=list(args))


class Options(unittest.TestCase):
    def test_reject_file_options_and_invalid_arguments(self):
        rename = step("rename-prefab", "--prefab-id", "1", "--name", "a")
        for extra in ("--output", "--input", "--in-place", "--template", "--png", "--name"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                adapter.arguments(dict(rename, args=rename["args"] + [extra, "b"]))
        for invalid in (
            step("delete-prefab", "--prefab-id", "-1"),
            step("rename-prefab", "--prefab-id", "1", "--name", "--in-place"),
            step("set-scene-transform", "--object-id", "1", "--scale-x", "nan"),
            step("set-scene-transform", "--object-id", "1"),
            step("clone-prefab", "--source-prefab-id", "1", "--new-name", "A"),
            step("ui delete", "--controller-entry-id", "1", "--primitive-indexes", "1,-2"),
            step("pixel-art import-decoration", "--png", "image.png"),
            step("create-prefab", "--asset-id", "1", "--template", "other.gil"),
            dict(rename, output="elsewhere"),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                adapter.arguments(invalid)


@unittest.skipUnless(os.getenv("MILIASTRA_OPENGIL") and os.getenv("MILIASTRA_OPENGIL_FIXTURE"),
                     "requires openGil and its tests/fixtures/test1.gil")
class Integration(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.current = self.folder / "source.gil"
        self.current.write_bytes(Path(os.environ["MILIASTRA_OPENGIL_FIXTURE"]).read_bytes())

    def apply(self, cmd, *args):
        out = self.folder / f"{len(list(self.folder.iterdir()))}.gil"
        before = self.current.read_bytes()
        try:
            report = adapter.execute(step(cmd, *args), self.current, out)
        finally:
            self.assertEqual(self.current.read_bytes(), before)
        self.assertTrue(report["validation"]["valid"])
        json.dumps(report, allow_nan=False)
        self.current = out
        return report["result"]

    def create(self):
        self.apply("create-prefab", "--asset-id", "20001220", "--prefab-id", "1077938002")
        return "--prefab-id", "1077938002"

    def test_instance_transform_and_reference_protection(self):
        prefab = self.create()
        result = self.apply("create-scene-prefab-instance", *prefab, "--asset-id", "20001220",
                            "--pos-x", "3", "--rot-z", "15")
        target = "--object-id", str(result["objectId"])
        self.apply("set-scene-transform", *target, "--scale-y", "4")
        transform = self.apply("set-scene-transform", *target, "--pos-y", "1")["transform"]
        self.assertEqual(transform["position"]["x"], 3)
        self.assertEqual(transform["rotation"]["z"], 15)
        self.assertEqual(transform["scale"]["y"], 4)
        self.assertEqual(self.apply("set-scene-object-color", *target, "--color", "-65536")
                         ["after"]["color"], -65536)
        with self.assertRaisesRegex(ValueError, "in use"):
            self.apply("delete-prefab", *prefab)

    def test_clone_copy_delete_and_preview(self):
        with self.assertRaisesRegex(ValueError, "built-in"):
            self.apply("delete-prefab", "--prefab-id", "1090519041")
        prefab = self.create()
        self.assertEqual(self.apply("rename-prefab", *prefab, "--name", "Bench")["afterName"], "Bench")
        self.apply("prefab-tab create", "--name", "Seats")
        source = "--source-prefab-id", prefab[1], "--tab", "Seats"
        clone = self.apply("clone-prefab", *source, "--new-name", "Clone")
        self.apply("copy-prefab-to-tab", *source, "--name", "Copy")
        self.apply("delete-prefab", "--prefab-id", str(clone["newPrefabId"]))
        self.apply("create-prefab-preview", *prefab)
        with self.assertRaisesRegex(ValueError, "in use"):
            self.apply("delete-prefab", *prefab)

    def test_variables_decorations_and_ui(self):
        prefab = self.create()
        self.apply("custom-vars add", *prefab, "--name", "Label", "--type", "str")
        self.apply("custom-vars remove", *prefab, "--name", "Label")
        deco = self.apply("decoration add", *prefab, "--asset-id", "20001220", "--name", "D")
        self.assertEqual(deco["addedPrefabDecorations"], 1)
        ui = self.apply("ui set-color", "--controller-entry-id", "1073741840", "--primitive-index",
                        "0", "--color", "-65536")
        self.assertEqual(ui["after"]["color"], -65536)
