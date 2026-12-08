"""Regression scene R6: positive & negative controls for audit_scene.py composition/grounding/integrity gates."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit, out_dir
from scene_builder import MiliastraSceneBuilder, build_and_save

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("waterfalls_only", "bad_scene", "repeated_buildings"), required=True)
variant = ap.parse_known_args(argv)[0].variant

out = out_dir()
b = MiliastraSceneBuilder(f"R6_{variant}")
b.box("terrain", "ground_base", -25, 25, -25, 25, -1.0, 0.0, [0.45, 0.45, 0.42, 1.0])

if variant == "waterfalls_only":
    # 12 orthogonal waterfalls + 6 aqueduct piers: must NOT trigger clone_army_grid
    for i in range(12):
        x0 = -24.0 + i * 4.0
        b.box("water", f"fall_{i}", x0, x0 + 4.0, 12.0, 21.5, 0.0, 45.0, [0.4, 0.75, 0.92, 1.0])
    for i in range(6):
        x0 = -18.0 + i * 6.0
        b.box("infra", f"aqueduct_pier_{i}", x0, x0 + 3.0, -4.0, -1.0, 0.0, 12.0, [0.7, 0.7, 0.68, 1.0])
    b.box("building", "harbor_hall", -6.0, 2.0, -16.0, -10.0, 0.0, 6.0, [0.85, 0.82, 0.76, 1.0])
    b.box("building", "hero_tower", 6.0, 12.0, -16.0, -10.0, 0.0, 22.0, [0.82, 0.80, 0.74, 1.0])
elif variant == "repeated_buildings":
    # One building prefab reused 4x with varied yaw and spacing: MUST trigger repeated_building_prefab
    # even though clone_army_grid (orthogonal alignment) stays silent. Two others appear once each.
    for i, (pid, yaw) in enumerate(((20009101, 12.0), (20009101, -18.0), (20009102, 7.0),
                                    (20009101, 31.0), (20009103, -9.0), (20009101, 22.0))):
        b.add_entity("building", pid, f"house_{i}", -20.0 + i * 8.0, -8.0 + (i % 2) * 6.0, 0.0,
                     sx=5.0, sy=4.0, sz=4.5, rz=yaw)
else:
    # 6 identical orthogonal shop boxes: MUST trigger clone_army_grid
    for i in range(6):
        x0 = -21.0 + i * 7.0
        b.box("building", f"shop_box_{i}", x0, x0 + 5.0, -10.0, -5.0, 0.0, 4.0, [0.84, 0.78, 0.66, 1.0])
    # Extra grounded boxes so total >= 30 and primitive_ratio > 60%
    for i in range(18):
        x0 = -22.0 + (i % 9) * 5.0
        y0 = 4.0 + (i // 9) * 5.0
        b.box("prop", f"crate_block_{i}", x0, x0 + 1.0, y0, y0 + 1.0, 0.0, 1.0, [0.55, 0.40, 0.25, 1.0])
    # Bulk float_ok on grounded structural/terrain names (>15%): MUST trigger excessive_expected_float & structural_expected_float
    for i in range(4):
        b.expected_float.add(b.box("pier", f"pier_slab_{i}", -15.0 + i * 5.0, -13.0 + i * 5.0, -18.0, -16.0, 3.0, 3.5, [0.5, 0.4, 0.3, 1.0]))
        b.expected_float.add(b.box("rock", f"rim_rock_{i}", -15.0 + i * 5.0, -13.5 + i * 5.0, 16.0, 17.5, 4.0, 5.5, [0.4, 0.4, 0.42, 1.0]))

summary = build_and_save(
    b,
    blend_path=out / "scene.blend",
    request_path=out / "scene.request",
    export_mode="unlimited",
    use_plugin=False,
    native_preview=False,
)
emit("SCENE", {"variant": variant, "entities": summary["total_entities"], "expected_float_count": len(b.expected_float)})
