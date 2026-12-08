"""R2 alpha chain: 55%/82%/100% spheres in front of a red wall. RNA -> request -> gia -> render (issues 4.3, 4.4)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import emit, out_dir  # noqa: E402
from scene_builder import MiliastraSceneBuilder, build_and_save  # noqa: E402

out = out_dir()
b = MiliastraSceneBuilder("alpha_chain")
b.box("bg", "floor", -6, 6, -4, 5, -0.5, 0.0, [0.3, 0.32, 0.3, 1])
b.box("bg", "red_wall", -4, 4, 3.0, 3.5, 0.0, 4.0, [0.85, 0.05, 0.05, 1])
b.sphere("orb", "s55", -2.5, 0.0, 1.5, 2.0, 2.0, 2.0, [0.95, 0.95, 1.0, 1.0],
         opacity=55.0, collision=False, climbable=False)
b.sphere("orb", "s82", 0.0, 0.0, 1.5, 2.0, 2.0, 2.0, [0.95, 0.95, 1.0, 1.0],
         opacity=82.0, climbable=False)
b.sphere("orb", "s100", 2.5, 0.0, 1.5, 2.0, 2.0, 2.0, [0.95, 0.95, 1.0, 1.0])
s = build_and_save(b, blend_path=out / "scene.blend", request_path=out / "scene.request",
                   gia_path=out / "scene.gia", budget=200, use_plugin=True)
emit("SCENE", {k: s[k] for k in ("total_entities", "semi_transparent", "appearance_mismatches", "gia_verified")})
