"""Regression checks for pixel coordinates, cutout holes and visible shape budgets."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

try:
    import numpy as np
    from PIL import Image
    import scipy
except ImportError:
    np = None

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


@unittest.skipIf(np is None, "painting tests require NumPy, Pillow and SciPy")
class PaintingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        y, x = np.mgrid[:22, :32]
        self.pixels = np.uint8(np.stack((7*x, 10*y, 3*x+4*y), axis=-1))
        Image.fromarray(self.pixels).save(self.root / "in.png")

    def run_script(self, script, *args, image="in.png"):
        proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), image, *args],
                       cwd=self.root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_rows_preserve_hole_and_known_background(self):
        polygon = {"size": [32, 22], "polygons": [{
            "outer": [[5, 3], [26, 3], [26, 19], [5, 19]],
            "holes": [[[11, 8], [20, 8], [20, 14], [11, 14]]],
        }]}
        (self.root / "poly.json").write_text(json.dumps(polygon))
        self.run_script("prepare_painting_cutout.py", "--polygons", "poly.json",
                        "--out-mask", "mask.png", "--fill", "rows", "--out-background", "bg.png")
        mask = np.array(Image.open(self.root / "mask.png")) > 0
        self.assertTrue(mask[5, 10])
        self.assertFalse(mask[11, 15])
        result = np.array(Image.open(self.root / "bg.png"))
        np.testing.assert_array_equal(result[~mask], self.pixels[~mask])

    def test_cutout_respects_exif_orientation(self):
        exif = Image.Exif()
        exif[274] = 6  # Display the encoded pixels rotated 90 degrees clockwise.
        reference = self.root / "phone.jpg"
        Image.fromarray(self.pixels).save(reference, exif=exif)
        mask = np.zeros((32, 22), dtype=np.uint8)
        mask[5:13, 12:18] = 255
        Image.fromarray(mask).save(self.root / "display-mask.png")
        Image.fromarray(np.rot90(mask)).save(self.root / "tagged-mask.png", exif=exif)
        with Image.open(reference) as encoded:
            expected = np.rot90(np.array(encoded), -1)
        for name in ("display-mask.png", "tagged-mask.png"):
            with self.subTest(mask=name):
                self.run_script("prepare_painting_cutout.py", "--mask", name, "--out-mask", "cutout.png",
                                "--fill", "rows", "--out-background", "bg.png", image=reference.name)
                np.testing.assert_array_equal(np.array(Image.open(self.root / "cutout.png")), mask)
                result = np.array(Image.open(self.root / "bg.png"))
                np.testing.assert_array_equal(result[mask == 0], expected[mask == 0])

    def test_poisson_fill_uses_only_known_background_gradients(self):
        mask = np.zeros(self.pixels.shape[:2], dtype=np.uint8)
        mask[5:17, 10:22] = 255
        background = np.empty_like(self.pixels)
        background[:] = (32, 80, 128)
        image = background.copy()
        image[mask > 0] = (240, 16, 64)
        Image.fromarray(image).save(self.root / "in.png")
        Image.fromarray(mask).save(self.root / "mask.png")
        self.run_script("prepare_painting_cutout.py", "--mask", "mask.png", "--out-mask", "cutout.png",
                        "--fill", "patches", "--seams", "poisson", "--patch-radius", "3",
                        "--out-background", "bg.png")
        np.testing.assert_array_equal(np.array(Image.open(self.root / "bg.png")), background)

    def test_fit_rejects_overwriting_input_or_another_output(self):
        source = self.root / "in.png"
        original = source.read_bytes()
        for options in [("--output", "in.png"), ("--output", "fit.json", "--report", "fit.json")]:
            with self.subTest(options=options):
                proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / "fit_painting_ellipses.py"),
                                       "in.png", "--budget", "10", *options],
                                      cwd=self.root, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertIn("distinct output paths", proc.stderr)
        self.assertEqual(source.read_bytes(), original)
        self.assertFalse((self.root / "fit.json").exists())

    @unittest.skipUnless(shutil.which("g++") or shutil.which("clang++"), "C++17 compiler required")
    def test_downscaled_mask_colors_come_from_foreground(self):
        mask = np.zeros(self.pixels.shape[:2], dtype=np.uint8)
        mask[6:16, 8:24] = 255
        foreground = (240, 16, 64)
        image = np.empty_like(self.pixels)
        image[:] = (32, 80, 128)
        image[mask > 0] = foreground
        Image.fromarray(image).save(self.root / "in.png")
        Image.fromarray(mask).save(self.root / "mask.png")
        self.run_script("fit_painting_ellipses.py", "--mask", "mask.png", "--output", "shapes.json",
                        "--budget", "10", "--max-side", "16")
        document = json.loads((self.root / "shapes.json").read_bytes())
        self.assertEqual((document["width"], document["height"]), (16, 11))
        self.assertEqual({tuple(shape["color"]) for shape in document["shapes"]}, {(*foreground, 255)})

    @unittest.skipUnless(shutil.which("g++") or shutil.which("clang++"), "C++17 compiler required")
    def test_tiny_mask_preserves_canvas_coordinates_and_actual_count(self):
        mask = np.zeros((22, 32), dtype=np.uint8)
        mask[0, 0] = mask[-1, -1] = 255
        Image.fromarray(mask).save(self.root / "mask.png")
        self.run_script("fit_painting_ellipses.py", "--mask", "mask.png", "--output", "shapes.json",
                        "--budget", "12", "--refine-passes", "1", "--preview", "fit.png", "--report", "report.json")
        shapes = json.loads((self.root / "shapes.json").read_bytes())["shapes"]
        self.assertEqual(len(shapes), 2)
        centers = {tuple(int(v) for v in shape["data"][:2]) for shape in shapes}
        self.assertEqual(centers, {(0, 0), (31, 21)})
        result = np.array(Image.open(self.root / "fit.png"))
        np.testing.assert_array_equal(result[:, :, 3], mask)
        np.testing.assert_array_equal(result[mask > 0, :3], self.pixels[mask > 0])
        report = json.loads((self.root / "report.json").read_bytes())
        self.assertEqual(report["covered_mask_topology_8"]["components"], 2)


if __name__ == "__main__":
    unittest.main()
