"""R1 deep well: -30 m shaft + 8 houses at ground. Verifies render focus does not collapse (issue 4.2)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import emit, out_dir  # noqa: E402
from scene_builder import P_BOX, MiliastraSceneBuilder, build_and_save, tangent_yaw  # noqa: E402

out = out_dir()
b = MiliastraSceneBuilder("deep_well")
GROUND, STONE, WALL, ROOF = [0.45, 0.5, 0.4, 1], [0.4, 0.42, 0.46, 1], [0.85, 0.8, 0.7, 1], [0.55, 0.28, 0.2, 1]
for nm, x0, x1, y0, y1 in (("w", -30, -10, -30, 30), ("e", 10, 30, -30, 30), ("n", -10, 10, 10, 30), ("s", -10, 10, -30, -10)):
    b.box("town", f"ground_{nm}", x0, x1, y0, y1, -1.0, 0.0, GROUND)
for layer in range(6):
    z1 = -5.0 * layer
    for k in range(16):
        phi = k * 22.5
        b.add_entity("well", P_BOX, f"well_{layer}_{k}", 7 * math.cos(math.radians(phi)), 7 * math.sin(math.radians(phi)),
                     z1 - 2.5, 3.0, 1.0, 5.0, ry=tangent_yaw(phi), color=STONE)
b.box("well", "well_floor", -9, 9, -9, 9, -31.0, -30.0, STONE)
for i, (x, y) in enumerate([(-20, -20), (-20, 0), (-20, 20), (20, -20), (20, 0), (20, 20), (0, 20), (0, -20)]):
    h = 4.0 + (i % 3)
    b.box("town", f"house_{i}", x - 3, x + 3, y - 3, y + 3, 0.0, h, WALL)
    b.box("town", f"roof_{i}", x - 3.4, x + 3.4, y - 3.4, y + 3.4, h, h + 1.2, ROOF)
s = build_and_save(b, blend_path=out / "scene.blend", request_path=out / "scene.request", budget=200, use_plugin=True)
emit("SCENE", {"entities": s["total_entities"], "export_mode": s["export_mode"]})
