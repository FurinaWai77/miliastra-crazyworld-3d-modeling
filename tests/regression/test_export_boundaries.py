"""Guard exported scene transforms, flags and circular placement."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from export_gia import export_request_to_gia, normalize_input_document
from scene_builder import MiliastraSceneBuilder, P_BOX


class ExportBoundaryTests(unittest.TestCase):
    def test_format_mismatch_rejected_before_export_or_comparison(self):
        for group, entry in (
            ("entities", {"collision": False}),
            ("entities", {"collision": {"is_active": "false"}}),
            ("entities", {"position": {"xx": 2}}),
            ("entities", {"unit": {"is_static": "false"}}),
            ("entities", {"appearance": {"custom_color_enabled": "false"}}),
            ("components", {"collision": {"is_active": False}}),
            ("components", {"scale": [True, 1, 1]}),
            ("components", {"rot": [1, 0, 0], "rotation": [0, 0, 0]}),
        ):
            with self.subTest(group=group, entry=entry), tempfile.TemporaryDirectory() as tmp:
                doc = {group: [{"prefab_id": P_BOX, **entry}]}
                out = Path(tmp) / "bad.gia"
                with self.assertRaises(ValueError):
                    export_request_to_gia(doc, out)
                self.assertFalse(out.exists())
                with self.assertRaises(ValueError):
                    normalize_input_document(doc)

    def test_native_and_component_collision_settings(self):
        for doc in ({"entities": [{"prefab_id": P_BOX, "collision": {"is_active": False}}]},
                    {"components": [{"shape": "box", "collision": False}]}):
            self.assertFalse(normalize_input_document(doc)[0][0]["collision"]["is_active"])

    def test_full_arc_excludes_duplicate_endpoint(self):
        for end in (-360, 360, 90):
            builder = MiliastraSceneBuilder()
            builder.arc_line("test", "wall", P_BOX, 0, 0, 8, 0, 0, end, 12)
            positions = [e["position"] for e in builder.entities]
            self.assertEqual(len({(p["x"], p["z"]) for p in positions}), 12)
            if end == 90:
                self.assertEqual((positions[-1]["x"], positions[-1]["z"]), (0, 8))


if __name__ == "__main__":
    unittest.main()
