"""R3 hanging / wall-mounted / floating parts: grounding classification (issues 4.5, 4.8).

Needs out/bounds.json produced by prefab_bounds.py (runner does this first).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import emit, out_dir  # noqa: E402
from scene_builder import P_BOX, MiliastraSceneBuilder, build_and_save  # noqa: E402

out = out_dir()
b = MiliastraSceneBuilder("hang_mount", bounds_path=out / "bounds.json")
G, S = [0.4, 0.45, 0.35, 1], [0.5, 0.5, 0.55, 1]
b.box("env", "floor", -10, 10, -10, 10, -0.5, 0.0, G)
b.box("env", "wall", -6, 6, 5.0, 5.5, 0.0, 4.0, S)
b.box("env", "post_l", -3.2, -2.8, -0.2, 0.2, 0.0, 2.9, S)
b.box("env", "post_r", 2.8, 3.2, -0.2, 0.2, 0.0, 2.9, S)
b.box("env", "beam", -3.0, 3.0, -0.1, 0.1, 2.9, 3.1, S)
# lantern origin is at its TOP -> anchor top under the beam; designed hanging part
b.fit("prop", "lantern_hang", 20001172, 0.0, 0.0, 2.9, anchor="top", float_ok=True)
# rail origin is centered -> bottom anchor puts feet on the floor
b.fit("prop", "rail_floor", 20001313, 0.0, -4.0, 0.0)
b.run_line("prop", "railrun_", 20001313, (-5.0, -7.0), (5.0, -7.0), 0.0)
b.fit("prop", "pine_ground", 20001198, 6.0, -6.0, 0.0)
b.fit("prop", "bench_ground", 20001510, -6.0, -3.0, 0.0)
# wall-mounted plaque: touches the wall, bottom far above floor; designed
b.add_entity("prop", P_BOX, "plaque_wall", 0.0, 4.95, 1.9, 2.0, 0.1, 0.8, color=[0.8, 0.6, 0.2, 1], float_ok=True)
# genuine defect: stone lamp (base-flush pivot) hovering 1 m above the floor, NOT flagged
b.fit("prop", "stray_lamp", 20001015, 3.0, -2.0, 1.0)
s = build_and_save(b, blend_path=out / "scene.blend", request_path=out / "scene.request", budget=200, use_plugin=True)
emit("SCENE", {"entities": s["total_entities"], "warnings": s["warnings"]})
