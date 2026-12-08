"""Focused tests for the native geometric painting adapter (no Blender needed)."""

import argparse
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from geometric_art import assign_layers, parse_shapes, place_shape, representable
from scene_builder import MiliastraSceneBuilder


def _matmul3(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _game_to_blender_rot(rx: float, ry: float, rz: float):
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    mx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    my = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    mz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    swap = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]
    return _matmul3(swap, _matmul3(_matmul3(my, _matmul3(mx, mz)), swap))


class GeometricArtTests(unittest.TestCase):
    def test_bounded_ellipse_and_rectangle_order(self):
        doc = {"shapes": [
            {"type": 1, "data": [0, 0, 100, 80], "color": [2, 3, 4, 255]},
            {"type": 16, "data": [40, 40, 20, 10, 45], "color": [255, 0, 0, 255]},
            {"type": 32, "data": [42, 40, 5], "color": [0, 0, 255, 255]},
            {"type": 8, "data": [90, 8, 5, 5], "color": [1, 2, 3, 255]},
        ]}
        shapes = parse_shapes(doc, 100, 80)
        self.assertEqual(assign_layers(shapes), [0, 1, 2, 1])

    def test_touching_bounds_are_given_distinct_layers(self):
        shapes = parse_shapes({"shapes": [
            {"type": 1, "data": [0, 0, 5, 5], "color": [0, 0, 0, 255]},
            {"type": 1, "data": [5, 0, 10, 5], "color": [0, 0, 0, 255]},
        ]}, 10, 5)
        self.assertEqual(assign_layers(shapes), [0, 1])

    def test_outside_and_translucent_shapes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            parse_shapes({"shapes": [{"type": 16, "data": [0, 2, 2, 1, 20], "color": [0, 0, 0, 255]}]}, 10, 10)
        with self.assertRaisesRegex(ValueError, "transparent"):
            parse_shapes({"shapes": [{"type": 32, "data": [5, 5, 2], "color": [0, 0, 0, 128]}]}, 10, 10)

    def test_unknown_shapes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "supported types"):
            parse_shapes({"shapes": [{"type": 4, "data": [0, 0, 1, 0, 0, 1], "color": [0, 0, 0, 255]}]}, 10, 10)

    def test_scale_precision_checks_both_ellipse_dimensions(self):
        shapes = parse_shapes({"shapes": [
            {"type": 16, "data": [5, 5, 2, 0.001, 0], "color": [1, 2, 3, 255]},
            {"type": 16, "data": [5, 5, 2, 0.01, 0], "color": [1, 2, 3, 255]},
        ]}, 10, 10)
        self.assertFalse(representable(shapes[0], 0.01))
        self.assertTrue(representable(shapes[1], 0.01))

    def test_place_shape_rotation_orientation_and_angle_normalization(self):
        args = argparse.Namespace(image_width=100, image_height=80, thickness=0.02, layer_spacing=0.0005)
        scale = 0.04
        for angle in (0, 30, 45, 90, 135, 250, 359):
            builder = MiliastraSceneBuilder("rot_test")
            shape = parse_shapes({"shapes": [
                {"type": 16, "data": [50, 40, 10, 5, angle], "color": [10, 20, 30, 255]},
            ]}, 100, 80)[0]
            place_shape(builder, shape, layer=2, index=1, scale=scale, args=args)
            ent = builder.entities[0]
            rot = ent["rotation"]
            self.assertGreaterEqual(rot["x"], -180.0)
            self.assertLess(rot["x"], 180.0)
            bm = _game_to_blender_rot(rot["x"], rot["y"], rot["z"])
            rad = math.radians(angle)
            # Local X -> (cos a, 0, -sin a), Local Y -> (-sin a, 0, -cos a), Local Z -> (0, 1, 0)
            for got, exp in zip([bm[i][0] for i in range(3)], (math.cos(rad), 0.0, -math.sin(rad))):
                self.assertAlmostEqual(got, exp, places=4)
            for got, exp in zip([bm[i][1] for i in range(3)], (-math.sin(rad), 0.0, -math.cos(rad))):
                self.assertAlmostEqual(got, exp, places=4)
            for got, exp in zip([bm[i][2] for i in range(3)], (0.0, 1.0, 0.0)):
                self.assertAlmostEqual(got, exp, places=4)
            self.assertAlmostEqual(ent["position"]["z"], -0.001, places=4)
            self.assertIn(ent["local_id"], builder.expected_float)

    def test_place_shape_rectangle_and_circle_coords_and_color(self):
        args = argparse.Namespace(image_width=100, image_height=50, thickness=0.02, layer_spacing=0.0005)
        scale = 0.04
        builder = MiliastraSceneBuilder("geom_test")
        shapes = parse_shapes({"shapes": [
            {"type": 1, "data": [0, 0, 100, 50], "color": [12, 34, 56, 255]},
            {"type": 32, "data": [25, 10, 5], "color": [200, 150, 100, 255]},
        ]}, 100, 50)
        place_shape(builder, shapes[0], layer=0, index=0, scale=scale, args=args)
        place_shape(builder, shapes[1], layer=1, index=1, scale=scale, args=args)
        rect, circ = builder.entities
        self.assertEqual(rect["prefab_id"], 10009001)
        self.assertEqual(rect["position"], {"x": 0.0, "y": 1.0, "z": 0.0})
        self.assertEqual(rect["scale"], {"x": 4.0, "y": 2.0, "z": 0.02})
        self.assertEqual(circ["prefab_id"], 10009008)
        self.assertEqual(circ["position"], {"x": -1.0, "y": 1.6, "z": -0.0005})
        self.assertEqual(circ["scale"], {"x": 0.4, "y": 0.02, "z": 0.4})
        self.assertEqual(circ["appearance"]["color_rgb"], (200 << 16) | (150 << 8) | 100)
        self.assertEqual(circ["appearance"]["opacity"], 100.0)
        self.assertEqual(builder.expected_float, {rect["local_id"], circ["local_id"]})


if __name__ == "__main__":
    unittest.main()
