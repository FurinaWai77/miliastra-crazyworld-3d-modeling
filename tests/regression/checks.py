"""Post-build assertions run inside Blender:  --python checks.py -- --scene alpha|hang|ring --blend scene.blend"""
import argparse
import json
import math
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILL / "scripts"))

import bpy  # noqa: E402

from bl_eval import bounds_of, entity_vertices  # noqa: E402
from probe_rotation import ang_err, axes_of  # noqa: E402
from scene_builder import RX90_DISC, ensure_miliastra_loaded, radial_yaw, tangent_yaw  # noqa: E402


def emit(name, ok, **kw):
    print("CHECK=" + json.dumps({"name": name, "ok": bool(ok), **kw}, ensure_ascii=False))


def wrap(x):
    return (x + 180.0) % 360.0 - 180.0


def scene_objects(blend):
    ensure_miliastra_loaded()
    bpy.ops.wm.open_mainfile(filepath=blend)
    bpy.context.view_layer.update()
    verts = entity_vertices()
    objs = {o.name: o for o in bpy.data.objects if "gil_entity_id" in o}
    return objs, (lambda n: verts[str(objs[n]["gil_entity_id"])])


def check_alpha(blend):
    objs, _ = scene_objects(blend)
    for name, want in (("s55", 55.0), ("s82", 82.0), ("s100", 100.0)):
        got = objs[name].miliastra_model_properties.opacity
        emit(f"blend_rna_opacity_{name}", abs(got - want) < 1e-3, want=want, got=round(got, 3))


def check_hang(blend):
    _, vs = scene_objects(blend)
    emit("fit_rail_feet_on_floor", abs(bounds_of(vs("rail_floor"))[0][2]) <= 0.02, z=round(bounds_of(vs("rail_floor"))[0][2], 4))
    emit("fit_pine_feet_on_floor", abs(bounds_of(vs("pine_ground"))[0][2]) <= 0.02, z=round(bounds_of(vs("pine_ground"))[0][2], 4))
    emit("fit_bench_feet_on_floor", abs(bounds_of(vs("bench_ground"))[0][2]) <= 0.02, z=round(bounds_of(vs("bench_ground"))[0][2], 4))
    top = bounds_of(vs("lantern_hang"))[1][2]
    emit("fit_lantern_top_at_beam", abs(top - 2.9) <= 0.02, top=round(top, 4))


def check_ring(blend):
    _, vs = scene_objects(blend)
    # formulas vs the fortress evidence (layout.py): tangent yaw = -(phi+90); rx=90 disc yaw = 90 - phi
    ok_f = all(abs(wrap(tangent_yaw(p) - wrap(-(p + 90.0)))) < 1e-6 and abs(wrap(radial_yaw(p, RX90_DISC) - wrap(90.0 - p))) < 1e-6
               for p in range(0, 360, 15))
    emit("yaw_formulas_match_evidence", ok_f)
    worst = {"ring": 0.0, "spoke": 0.0, "disc": 0.0}
    for k in range(24):
        worst["ring"] = max(worst["ring"], ang_err(axes_of(vs(f"ring_{k}"))[0]["heading"], (15.0 * k + 90.0) % 180.0))
    for k in range(8):
        worst["spoke"] = max(worst["spoke"], ang_err(axes_of(vs(f"spoke_{k}"))[0]["heading"], (45.0 * k) % 180.0))
        worst["disc"] = max(worst["disc"], ang_err(axes_of(vs(f"disc_{k}"))[2]["heading"], (45.0 * k) % 180.0))
    for kind, err in worst.items():
        emit(f"ring_heading_{kind}", err <= 2.0, worst_err_deg=round(err, 3))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, choices=("alpha", "hang", "ring"))
    ap.add_argument("--blend", required=True)
    a = ap.parse_args(argv)
    {"alpha": check_alpha, "hang": check_hang, "ring": check_ring}[a.scene](a.blend)
