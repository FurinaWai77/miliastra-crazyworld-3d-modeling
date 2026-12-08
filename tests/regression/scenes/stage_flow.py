"""R5 stage flow + over-budget (issues 4.1, 4.7, 4.10). One build per Blender process:
   --stage blockout : gate rejects blockout in a final build, then blockout-only build is allowed
   --stage final    : same layout with real prefabs fitted from measured bounds
   --stage over     : 250 boxes requested in classic -> must fall back to unlimited, flagged
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import emit, out_dir  # noqa: E402
from scene_builder import MiliastraSceneBuilder, build_and_save  # noqa: E402

out = out_dir()
ap = argparse.ArgumentParser()
ap.add_argument("--stage", required=True, choices=("blockout", "final", "over"))
ap.add_argument("--out")
stage = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:])[0].stage

if stage == "blockout":
    import bpy

    render = bpy.context.scene.render
    render.resolution_percentage = 50
    render.image_settings.file_format = "JPEG"
    render.use_border = True
    render.use_crop_to_border = True
    render.border_max_x = 0.75
    render.use_multiview = True
    render.image_settings.views_format = "INDIVIDUAL"
    bo = MiliastraSceneBuilder("stage")
    bo.mass("keep", 0, 0, 10, 8, 0.0, 6.0)
    bo.mass("tower", 8, 0, 3, 3, 0.0, 12.0)
    try:
        build_and_save(bo, blend_path=out / "gate.blend", request_path=out / "gate.request", budget=200)
        gate = False
    except ValueError:
        gate = True
    emit("CHECK", {"name": "blockout_gate_rejects_final", "ok": gate})
    s = build_and_save(bo, blend_path=out / "scene.blend", request_path=out / "scene.request", budget=200, allow_blockout=True, use_plugin=True)
    emit("SCENE", {"categories": s["categories"]})
elif stage == "final":
    f = MiliastraSceneBuilder("stage")
    f.fit("keep", "keep_base", 20001307, 0, 0, 0.0, w=10.0, d=8.0, h=2.0)
    f.fit("tower", "tower_post", 20001015, 8, 0, 0.0, h=12.0)
    s = build_and_save(f, blend_path=out / "scene.blend", request_path=out / "scene.request", gia_path=out / "scene.gia", budget=200, use_plugin=True)
    emit("SCENE", {"categories": s["categories"], "gia_verified": s["gia_verified"]})
else:
    ob = MiliastraSceneBuilder("overflow")
    for i in range(250):
        x, y = (i % 25) * 2.0, (i // 25) * 2.0
        ob.box("fill", f"cube_{i}", x, x + 1.5, y, y + 1.5, 0.0, 1.0, [0.6, 0.6, 0.6, 1])
    s = build_and_save(ob, blend_path=out / "scene.blend", request_path=out / "scene.request", export_mode="classic", use_plugin=True)
    emit("SCENE", {k: s[k] for k in ("total_entities", "export_mode", "export_mode_requested", "export_mode_fallback", "warnings")})
