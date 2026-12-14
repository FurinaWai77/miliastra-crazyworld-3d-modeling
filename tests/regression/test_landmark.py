"""CLI tests of local references, real render-manifest readers and review records."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/check_landmark.py"


def save_fixture(path, color):
    # Distinct in-memory test swatches, not user references.
    Image.new("RGB", (60, 40), color).save(path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


class LandmarkTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.spec = dict(scope="site", target="Example 2", pending=[], views={})
        for i, (name, role) in enumerate((("ref_match", "plan"), ("side", "height"))):
            ref = self.root / f"original-{i}.png"
            points = {k: dict(reference=xy, blockout=xy, final=xy)
                      for k, xy in zip("ABC", ((.1, .1), (.7, .2), (.2, .6)))}
            self.spec["views"][name] = dict(role=role, source=ref.name, image=ref.name, points=points,
                                            sha256=save_fixture(ref, (100, i, 0)), tolerance=.025)
        for j, stage in enumerate(("blockout", "final")):
            folder = self.root / stage
            folder.mkdir()
            self.spec[stage] = stage
            manifest = dict(version=1, settings=dict(resolution=[60, 40]), views=[])
            for i, (name, view) in enumerate(self.spec["views"].items()):
                image = folder / f"{name}.png"
                sha = save_fixture(image, (10, i, j))
                view[stage] = dict(review="Pier aligned at the lower edge", sha256=sha)
                manifest["views"].append(dict(name=name, kind="vista", file=image.name, sha256=sha,
                    location=[2, 1, 3+i], target=[0, 0, 0], lens=35, cutaway=[],
                    hide_backdrop=False, scale_mannequin=False))
            (folder / "render_manifest.json").write_text(json.dumps(manifest), encoding="utf8")
        self.primary = self.spec["views"]["ref_match"]

    def verify(self, code, stage="final"):
        path = self.root / "landmark.json"
        path.write_text(json.dumps(self.spec), encoding="utf8")
        run = subprocess.run([sys.executable, "-B", str(SCRIPT), str(path), "--stage", stage],
                             capture_output=True)
        self.assertEqual(run.returncode, code, run.stderr or run.stdout)
        result = json.loads(run.stdout)
        self.assertEqual(result["evidence_complete"], code == 0)
        return result

    def test_complete_and_pending(self):
        self.verify(0)
        self.spec["pending"] = ["Unverified bridge"]
        self.assertIn("Unverified bridge", self.verify(1)["errors"])

    def test_final_outlier_does_not_prevent_earlier_gate(self):
        self.primary["points"]["A"]["final"] = [.2, .2]
        self.verify(0, "blockout")
        self.assertIn("ref_match/final/A", self.verify(1)["errors"][0])

    def test_missing_height_view(self):
        del self.spec["views"]["side"]
        self.verify(2)
        self.spec["scope"] = "building"
        self.verify(0)

    def test_source_changed(self):
        save_fixture(self.root / self.primary["image"], (1, 1, 1))
        self.verify(2)

    def test_changed_camera(self):
        path = self.root / "final/render_manifest.json"
        record = json.loads(path.read_bytes())
        record["views"][0]["lens"] = 40
        path.write_text(json.dumps(record), encoding="utf8")
        self.verify(2)

    def test_stale_review(self):
        self.primary["final"]["sha256"] = self.primary["blockout"]["sha256"]
        self.verify(2)

    def test_missing_review_or_bad_controls(self):
        self.primary["blockout"]["review"] = " "
        self.verify(2)
        self.primary["blockout"]["review"] = "Reviewed"
        self.primary["points"]["C"]["reference"] = [.1, .1]
        self.verify(2)


if __name__ == "__main__":
    unittest.main()
