"""R4 ring layout: tangent rails, radial spokes and rx=90 discs on circles (issue 4.6)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import emit, out_dir  # noqa: E402
from scene_builder import (  # noqa: E402
    P_CYL, RX90_DISC, MiliastraSceneBuilder, build_and_save, radial_yaw,
)
import math  # noqa: E402

out = out_dir()
b = MiliastraSceneBuilder("ring_layout", bounds_path=out / "bounds.json")
b.box("env", "floor", -22, 22, -22, 22, -0.5, 0.0, [0.4, 0.45, 0.35, 1])
b.arc_line("ring", "ring_", 20001313, 0, 0, 12.0, 0.0, 0.0, 345.0, 24, facing="tangent")
b.arc_line("spoke", "spoke_", 20001313, 0, 0, 6.0, 0.0, 0.0, 315.0, 8, facing="radial_out")
for k in range(8):
    phi = 45.0 * k
    a = math.radians(phi)
    b.prefab("disc", P_CYL, f"disc_{k}", 17.0 * math.cos(a), 17.0 * math.sin(a), 2.0, sx=3.0, sy=3.0, sz=0.3,
             yaw=radial_yaw(phi, RX90_DISC), rx=90.0, color=[0.3, 0.3, 0.8, 1])
s = build_and_save(b, blend_path=out / "scene.blend", request_path=out / "scene.request", budget=200, use_plugin=True)
emit("SCENE", {"entities": s["total_entities"]})
