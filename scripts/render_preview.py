#!/usr/bin/env python3
"""One-command 5-angle visual QA renderer for Miliastra 3D Blender scenes.

Run inside headless Blender (single-line, PowerShell & Bash compatible):
  blender --background --python scripts/render_preview.py -- --blend scene.blend --request scene.request --out-dir work/renders

Auto-fits 5 standard QA cameras to the scene bounding box (with 3D height awareness & sightline occlusion avoidance):
  01_overview_34.png        (elevated front-right 3/4 bird's-eye overview)
  02_front_eye_level.png    (grounded human eye-level Z=1.55m looking toward front facade)
  03_rear_side_34.png       (elevated back-left 3/4 view)
  04_closeup_entry.png      (tight front-right 3/4 close-up on entrance / eaves / hero details)
  05_top_down.png           (top-down layout & roof/terrain hole check)

Restores serialized `.request` appearance colors (`color_rgb` + `opacity`) in-memory without modifying `.blend`.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FOLIAGE_ROOF_KEYWORDS = ("竹", "树", "松", "屋顶", "瓦顶", "tree", "bamboo", "roof")
LANTERN_KEYWORDS = ("灯笼", "石灯", "路灯", "壁灯", "灯", "lantern", "lamp")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render 5 standard visual QA views of a Miliastra .blend scene.")
    ap.add_argument("--blend", required=True, help="Path to input .blend file")
    ap.add_argument("--request", help="Optional companion .request JSON (restores serialized appearance colors)")
    ap.add_argument("--out-dir", required=True, help="Output directory for PNG renders")
    ap.add_argument("--width", type=int, default=1280, help="Render width (default 1280)")
    ap.add_argument("--height", type=int, default=800, help="Render height (default 800)")
    ap.add_argument("--eye-height", type=float, default=1.55, help="Reference human eye height in meters (default 1.55)")
    ap.add_argument("--focus", choices=("auto", "bbox"), default="auto",
                    help="auto: aim at the density-weighted ground band (robust to deep wells / tall spires); bbox: legacy full-bbox aiming")
    ap.add_argument("--ground-z", type=float, help="Override the walkable ground Z used for eye-level views")
    ap.add_argument("--focus-z", type=float, help="Override the Z of the aim point for overview/rear views")
    ap.add_argument("--no-alpha", action="store_true", help="Ignore appearance.opacity (legacy opaque rendering)")
    ap.add_argument("--lighting", choices=("day", "dusk", "night", "overcast", "interior"), default="day",
                    help="Lighting mood preset (night/dusk/interior spawn warm lantern point lights; interior/cutaway add indoor bounce fill; overcast softens shadows)")
    ap.add_argument("--no-sightline-adjust", action="store_true",
                    help="Disable automatic camera sightline occlusion avoidance")
    ap.add_argument("--cameras", help="Optional JSON file of signature vistas ([{name, location, target, lens}] or {vistas: [...]}); `<request>.vistas.json` is auto-loaded if present")
    ap.add_argument("--hide-cutaway", default="", help="Comma-separated name substrings (e.g. ceiling,roof,天花板,屋顶) hidden during overview/top-down views for interior cutaway QA")
    return ap.parse_args(argv)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def apply_request_colors(req_path: Path, use_alpha: bool = True) -> tuple[int, int]:
    """Apply serialized color_rgb (+ opacity) as preview materials. Returns (applied, semi_transparent_applied)."""
    req_data = json.loads(req_path.read_bytes())
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    from native_appearance import apply_native_appearance
    appearance_by_eid = {int(e['entity_id']): e.get('appearance') or {} for e in req_data.get('entities', [])}
    native_cache = {}
    for obj in bpy.context.scene.objects:
        eid = obj.get('gil_entity_id')
        if obj.get('miliastra_geometry_kind') == 'native_asset' and eid is not None and int(eid) in appearance_by_eid:
            unsupported = apply_native_appearance(obj, appearance_by_eid[int(eid)], native_cache)
            if unsupported:
                print(f"Native preview {obj.name}: unsupported {', '.join(unsupported)}")
    color_by_eid = {}
    for e in req_data.get("entities", []):
        app = e.get("appearance") or {}
        if app.get("custom_color_enabled") and isinstance(app.get("color_rgb"), int):
            rgb = int(app["color_rgb"])
            alpha = max(0.0, min(1.0, float(app.get("opacity", 100.0)) / 100.0)) if use_alpha else 1.0
            color_by_eid[int(e["entity_id"])] = (
                round(((rgb >> 16) & 0xFF) / 255.0, 4),
                round(((rgb >> 8) & 0xFF) / 255.0, 4),
                round((rgb & 0xFF) / 255.0, 4),
                round(alpha, 4),
            )

    mat_cache = {}
    col_cache = {}
    applied = 0
    semi = 0
    for obj in bpy.data.objects:
        eid = obj.get("gil_entity_id")
        if eid is None:
            continue
        rgba = color_by_eid.get(int(eid))
        if rgba is None:
            continue
        if obj.get("miliastra_geometry_kind") == "native_asset":
            continue
        app = appearance_by_eid.get(int(eid), {})
        if app.get('custom_material_enabled') and int(app.get('fill_material', 0)) in (6710, 6711):
            continue
        mat = mat_cache.get(rgba)
        if mat is None:
            mat = bpy.data.materials.new(f"QAPreview_{len(mat_cache):02d}")
            bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
            if bsdf:
                bsdf.inputs["Base Color"].default_value = (
                    srgb_to_linear(rgba[0]),
                    srgb_to_linear(rgba[1]),
                    srgb_to_linear(rgba[2]),
                    1.0,
                )
                bsdf.inputs["Roughness"].default_value = 0.68
                if rgba[0] > 0.75 and rgba[1] > 0.55 and rgba[2] < 0.30:
                    bsdf.inputs["Metallic"].default_value = 0.65
                    bsdf.inputs["Roughness"].default_value = 0.30
                if rgba[3] < 0.999 and "Alpha" in bsdf.inputs:
                    bsdf.inputs["Alpha"].default_value = rgba[3]
            if rgba[3] < 0.999:
                for attr, val in (("surface_render_method", "DITHERED"), ("blend_method", "BLEND"),
                                  ("show_transparent_back", False)):
                    try:
                        setattr(mat, attr, val)  # names differ across Blender versions
                    except Exception:
                        pass
            mat_cache[rgba] = mat
        is_semi = rgba[3] < 0.999

        if obj.type == "MESH" and obj.data is not None:
            obj.data = obj.data.copy()
            obj.data.materials.clear()
            obj.data.materials.append(mat)
            applied += 1
            semi += is_semi
        elif obj.instance_collection is not None:
            ic = obj.instance_collection
            key = (ic.name, rgba)
            col = col_cache.get(key)
            if col is None:
                col = bpy.data.collections.new(f"QACol_{len(col_cache):02d}")
                for src in ic.objects:
                    dup = src.copy()
                    if src.data is not None:
                        dup.data = src.data.copy()
                        if hasattr(dup.data, "materials"):
                            dup.data.materials.clear()
                            dup.data.materials.append(mat)
                    col.objects.link(dup)
                col_cache[key] = col
            obj.instance_collection = col
            applied += 1
            semi += is_semi
    return applied, semi


def _owner_name(inst) -> str:
    obj = inst.object
    cur = inst.parent if inst.is_instance and inst.parent else obj
    while cur is not None:
        if "gil_entity_id" in cur:
            return cur.name
        cur = cur.parent
    return obj.name


def build_scene_bvh():
    """Build a lightweight evaluated world-space BVH + per-face owner names and lantern centers."""
    deps = bpy.context.evaluated_depsgraph_get()
    g_verts, g_faces, face_names = [], [], []
    lantern_centers = []
    seen_lanterns = set()

    for inst in deps.object_instances:
        obj = inst.object
        if obj.type != "MESH" or obj.hide_viewport or obj.hide_render:
            continue
        oname = _owner_name(inst)
        mw = inst.matrix_world
        try:
            mesh = obj.to_mesh()
        except Exception:
            continue
        if not mesh or not mesh.polygons:
            if mesh:
                obj.to_mesh_clear()
            continue
        mesh.calc_loop_triangles()
        base = len(g_verts)
        world_vs = [mw @ v.co for v in mesh.vertices]
        g_verts.extend(world_vs)
        for tri in mesh.loop_triangles:
            g_faces.append((base + tri.vertices[0], base + tri.vertices[1], base + tri.vertices[2]))
            face_names.append(oname)
        if world_vs and oname not in seen_lanterns:
            low_name = oname.lower()
            if any(k in low_name for k in LANTERN_KEYWORDS):
                seen_lanterns.add(oname)
                xs = [v.x for v in world_vs]
                ys = [v.y for v in world_vs]
                zs = [v.z for v in world_vs]
                lantern_centers.append(Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5)))
        obj.to_mesh_clear()

    bvh = BVHTree.FromPolygons(g_verts, g_faces) if g_faces else None
    return bvh, face_names, lantern_centers


def adjust_camera_sightline(bvh, face_names, loc: Vector, tgt: Vector, fit_span: float, view_name: str):
    """Nudge camera away from foreground occluders when a ray toward target hits within 38% of distance."""
    if bvh is None:
        return loc, None
    vec = tgt - loc
    total_dist = vec.length
    if total_dist < 0.5:
        return loc, None
    dir_v = vec.normalized()
    hit_loc, _norm, fidx, hit_dist = bvh.ray_cast(loc, dir_v, total_dist)
    if hit_loc is None or hit_dist >= 0.38 * total_dist:
        return loc, None

    occluder = face_names[fidx] if fidx is not None and fidx < len(face_names) else "unknown"
    back_vec = -dir_v
    up_vec = Vector((0.0, 0.0, 1.0))
    right_vec = dir_v.cross(up_vec)
    if right_vec.length < 1e-4:
        right_vec = Vector((1.0, 0.0, 0.0))
    else:
        right_vec.normalize()

    lift_1 = 0.8 if view_name in ("02_front_eye_level.png", "04_closeup_entry.png") else 1.8
    candidates = [
        loc + back_vec * (0.25 * fit_span) + Vector((0.0, 0.0, lift_1)),
        loc + right_vec * (0.22 * fit_span) + Vector((0.0, 0.0, 0.6)),
        loc - right_vec * (0.22 * fit_span) + Vector((0.0, 0.0, 0.6)),
    ]
    if view_name == "02_front_eye_level.png":
        candidates.append(loc + dir_v * min(1.8, total_dist * 0.35) + Vector((0.0, 0.0, 0.3)))
    candidates.append(loc + back_vec * (0.45 * fit_span) + Vector((0.0, 0.0, 2.0)))

    best_loc = loc
    best_frac = hit_dist / total_dist
    for cand in candidates:
        cvec = tgt - cand
        cdist = cvec.length
        if cdist < 0.5:
            continue
        c_hit, _, _, c_hdist = bvh.ray_cast(cand, cvec.normalized(), cdist)
        frac = 1.0 if c_hit is None else (c_hdist / cdist)
        if c_hit is None or c_hdist >= 0.45 * cdist:
            return cand, {"view": view_name, "occluder": occluder, "adjusted": True}
        if frac > best_frac:
            best_frac = frac
            best_loc = cand

    if best_loc != loc:
        return best_loc, {"view": view_name, "occluder": occluder, "adjusted": True}
    return loc, None


def setup_lighting(scene, mode: str, lantern_centers: list[Vector], interior_center: Vector | None = None, interior_span: float = 10.0):
    if not scene.world:
        scene.world = bpy.data.worlds.new("QAWorld")
    bg = scene.world.node_tree.nodes.get("Background") if scene.world.node_tree else None

    if mode == "overcast":
        bg_col, bg_str = (0.80, 0.84, 0.88, 1.0), 1.15
        sun_col, sun_en, sun_rot = (0.96, 0.97, 1.0), 1.4, (62, 10, -25)
        fill_en = 1.1
    elif mode == "dusk":
        bg_col, bg_str = (0.26, 0.30, 0.46, 1.0), 0.55
        sun_col, sun_en, sun_rot = (1.0, 0.68, 0.38), 2.2, (74, 12, -50)
        fill_en = 0.35
    elif mode == "night":
        bg_col, bg_str = (0.05, 0.08, 0.16, 1.0), 0.30
        sun_col, sun_en, sun_rot = (0.62, 0.74, 1.0), 0.65, (50, -15, 120)
        fill_en = 0.20
    elif mode == "interior":
        bg_col, bg_str = (0.35, 0.32, 0.30, 1.0), 0.60
        sun_col, sun_en, sun_rot = (1.0, 0.92, 0.80), 1.2, (55, 10, -30)
        fill_en = 0.55
    else:  # day
        bg_col, bg_str = (0.74, 0.84, 0.96, 1.0), 0.85
        sun_col, sun_en, sun_rot = (1.0, 0.93, 0.82), 3.6, (46, 15, -36)
        fill_en = 0.75

    if bg:
        bg.inputs[0].default_value = bg_col
        bg.inputs[1].default_value = bg_str

    sun_data = bpy.data.lights.new("QASun", type="SUN")
    sun_data.energy = sun_en
    sun_data.color = sun_col
    sun_obj = bpy.data.objects.new("QASun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in sun_rot)

    fill_data = bpy.data.lights.new("QAFill", type="SUN")
    fill_data.energy = fill_en
    fill_data.color = (0.84, 0.90, 1.0)
    fill_obj = bpy.data.objects.new("QAFill", fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (math.radians(55), math.radians(-10), math.radians(140))

    if mode in ("night", "dusk", "interior"):
        for idx, lpos in enumerate(lantern_centers[:16]):
            pt_data = bpy.data.lights.new(f"QALanternGlow_{idx}", type="POINT")
            pt_data.energy = 160.0 if mode in ("night", "interior") else 45.0
            pt_data.color = (1.0, 0.68, 0.34)
            pt_data.shadow_soft_size = 0.35
            pt_obj = bpy.data.objects.new(f"QALanternGlow_{idx}", pt_data)
            scene.collection.objects.link(pt_obj)
            pt_obj.location = lpos
    if interior_center is not None and mode in ("interior", "night"):
        bounce_energy = max(250.0, interior_span * interior_span * (2.5 if mode == "interior" else 1.4))
        b_data = bpy.data.lights.new("QAInteriorFill", type="POINT")
        b_data.energy = bounce_energy
        b_data.color = (1.0, 0.84, 0.66)
        b_data.shadow_soft_size = max(1.0, interior_span * 0.15)
        b_obj = bpy.data.objects.new("QAInteriorFill", b_data)
        scene.collection.objects.link(b_obj)
        b_obj.location = interior_center


def compute_focus(mode: str, lo: Vector, hi: Vector, ground_override=None, focus_override=None) -> dict:
    """Pick the ground Z and aim Z. `bbox` = legacy; `auto` ignores deep voids and lone spires."""
    size = hi - lo
    ground = max(0.0, lo.z)
    core_h = size.z
    if mode != "bbox":
        deps = bpy.context.evaluated_depsgraph_get()
        tops = []
        for inst in deps.object_instances:
            obj = inst.object
            if obj.type != "MESH" or obj.hide_viewport or obj.hide_render:
                continue
            tops.append(max((inst.matrix_world @ Vector(c)).z for c in obj.bound_box))
        if tops:
            tops.sort()
            core_h = max(0.0, tops[min(len(tops) - 1, int(len(tops) * 0.95))] - ground)
    if ground_override is not None:
        ground = ground_override
    if focus_override is not None:
        z_mid = focus_override
    elif core_h > max(size.x, size.y) * 0.70:
        z_mid = ground + max(core_h * 0.45, 1.5)
    else:
        z_mid = ground + max(core_h * 0.35, 1.5)
    return {"mode": mode, "ground_z": round(ground, 3), "core_h": round(core_h, 3), "focus_z": round(z_mid, 3)}


def compute_scene_bbox():
    deps = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    for inst in deps.object_instances:
        obj = inst.object
        if obj.type != "MESH" or obj.hide_viewport or obj.hide_render:
            continue
        mw = inst.matrix_world
        for corner in obj.bound_box:
            p = mw @ Vector(corner)
            xs.append(p.x)
            ys.append(p.y)
            zs.append(p.z)
    if not xs:
        return Vector((-5, -5, 0)), Vector((5, 5, 5))
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def load_custom_vistas(args) -> list[dict]:
    """Load custom vista cameras from --cameras or companion `<request>.vistas.json`."""
    cam_path = None
    explicit = False
    if args.cameras:
        cam_path = Path(args.cameras).resolve()
        explicit = True
    elif args.request:
        candidate = Path(args.request).resolve()
        sidecar = candidate.with_name(candidate.name + ".vistas.json")
        if sidecar.is_file():
            cam_path = sidecar
    if cam_path is None:
        return []
    if not cam_path.is_file():
        if explicit:
            print(f"ERROR: --cameras file not found: {cam_path}", file=sys.stderr)
            sys.exit(2)
        return []
    data = json.loads(cam_path.read_text(encoding="utf-8"))
    vistas = data.get("vistas", []) if isinstance(data, dict) else data
    if not isinstance(vistas, list):
        return []
    return [v for v in vistas if isinstance(v, dict) and len(v.get("location", [])) >= 3 and len(v.get("target", [])) >= 3]


def main():
    args = parse_args()
    blend_p = Path(args.blend).resolve()
    if not blend_p.is_file():
        print(f"ERROR: .blend not found: {blend_p}", file=sys.stderr)
        sys.exit(2)

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(blend_p))
    scene = bpy.context.scene

    colored, semi_applied = 0, 0
    if args.request:
        req_p = Path(args.request).resolve()
        if not req_p.is_file():
            print(f"ERROR: .request not found: {req_p}", file=sys.stderr)
            sys.exit(2)
        colored, semi_applied = apply_request_colors(req_p, use_alpha=not args.no_alpha)

    bpy.context.view_layer.update()
    lo, hi = compute_scene_bbox()
    center = (lo + hi) * 0.5
    size = hi - lo
    span = max(size.x, size.y, 4.0)
    focus = compute_focus(args.focus, lo, hi, args.ground_z, args.focus_z)
    z_floor = focus["ground_z"]
    z_mid = focus["focus_z"]
    core_h = focus["core_h"]

    v_span = max(core_h, size.z * 0.90)
    fit_span = max(span, v_span * 2.05)

    bvh, face_names, lantern_centers = build_scene_bvh()

    # Probe walkable elevated deck Z (e.g., cliff boardwalks over water) without lifting normal courtyard cottages
    eye_base_z = z_floor
    if args.ground_z is None and bvh is not None:
        down = Vector((0.0, 0.0, -1.0))
        front_pt = Vector((center.x, lo.y + size.y * 0.16, hi.z + 1.0))
        f_hit, _, f_idx, _ = bvh.ray_cast(front_pt, down, (hi.z + 1.0) - z_floor + 2.0)
        f_owner = (face_names[f_idx] if f_idx is not None and f_idx < len(face_names) else "").lower()
        front_is_water_or_void = (f_hit is None) or (f_hit.z <= z_floor + 0.25 and any(k in f_owner for k in ("水", "海", "湖", "潭", "water", "sea", "lake")))
        if front_is_water_or_void:
            deck_hits = []
            deck_kws = ("栈道", "观景", "桥", "平台", "台基", "阶", "deck", "boardwalk", "bridge", "terrace", "platform", "pier")
            for dx in (-0.15, 0.0, 0.15):
                for dy in (0.25, 0.38, 0.48):
                    cur_origin = Vector((center.x + dx * size.x, lo.y + dy * size.y, hi.z + 1.0))
                    for _ in range(12):
                        hit_loc, norm, fidx, _ = bvh.ray_cast(cur_origin, down, (hi.z + 1.0) - z_floor)
                        if hit_loc is None:
                            break
                        owner = (face_names[fidx] if fidx is not None and fidx < len(face_names) else "").lower()
                        if (
                            norm.z > 0.75
                            and (z_floor + 1.2 <= hit_loc.z <= z_floor + core_h * 0.65)
                            and not any(k in owner for k in FOLIAGE_ROOF_KEYWORDS)
                            and any(k in owner for k in deck_kws)
                        ):
                            deck_hits.append(hit_loc.z)
                            break
                        cur_origin = hit_loc + Vector((0.0, 0.0, -0.02))
            if deck_hits:
                deck_hits.sort()
                eye_base_z = deck_hits[len(deck_hits) // 2]

    eye_back = max(2.5, v_span * 2.15 - size.y * 0.5, size.x * 1.15 - size.y * 0.5)
    if eye_base_z > z_floor + 1.0:
        eye_tgt_z = eye_base_z + args.eye_height - 0.15
    else:
        eye_tgt_z = eye_base_z + min(max(v_span * 0.45, 1.8), max(v_span * 0.52, 2.8))
    top_h = hi.z + max(size.x * 1.15, size.y * 1.65, 6.0)

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    interior_center = Vector((center.x, center.y, z_mid)) if (args.lighting == "interior" or bool(args.hide_cutaway)) else None
    setup_lighting(scene, args.lighting, lantern_centers, interior_center=interior_center, interior_span=span)

    cam_data = bpy.data.cameras.new("QACam")
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = [
        ("01_overview_34.png", Vector((center.x + fit_span * 0.80, center.y - fit_span * 0.90, z_floor + fit_span * 0.62)), Vector((center.x, center.y, z_mid)), 32.0),
        ("02_front_eye_level.png", Vector((center.x, lo.y - eye_back, eye_base_z + args.eye_height)), Vector((center.x, center.y, eye_tgt_z)), 38.0),
        ("03_rear_side_34.png", Vector((center.x - fit_span * 0.78, center.y + fit_span * 0.80, z_floor + fit_span * 0.52)), Vector((center.x, center.y, z_mid)), 34.0),
        ("04_closeup_entry.png", Vector((center.x + fit_span * 0.32, lo.y - max(1.8, fit_span * 0.28), eye_base_z + args.eye_height + 0.75)), Vector((center.x, center.y - size.y * 0.05, eye_base_z + min(max(v_span * 0.42, 2.0), 3.6))), 38.0),
        ("05_top_down.png", Vector((center.x, center.y - 0.05, top_h)), Vector((center.x, center.y, z_floor)), 35.0),
    ]

    cutaway_kws = [k.strip().lower() for k in (args.hide_cutaway or "").split(",") if k.strip()]
    cutaway_objs = []
    if cutaway_kws:
        for obj in bpy.context.scene.objects:
            lname = (str(obj.get("gil_entity_name") or "") + " " + obj.name).lower()
            if any(k in lname for k in cutaway_kws):
                cutaway_objs.append((obj, obj.hide_render))

    rendered = []
    sightline_adjustments = []
    for fname, loc, tgt, lens in views:
        hide_now = bool(cutaway_objs) and fname in ("01_overview_34.png", "05_top_down.png")
        for obj, orig_hide in cutaway_objs:
            obj.hide_render = True if hide_now else orig_hide
        final_loc = loc
        if not args.no_sightline_adjust and fname != "05_top_down.png":
            final_loc, adj = adjust_camera_sightline(bvh, face_names, loc, tgt, fit_span, fname)
            if adj:
                sightline_adjustments.append(adj)
        cam_data.lens = lens
        cam_obj.location = final_loc
        cam_obj.rotation_euler = (tgt - final_loc).to_track_quat("-Z", "Y").to_euler()
        out_p = out_dir / fname
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(out_p))
    for obj, orig_hide in cutaway_objs:
        obj.hide_render = orig_hide

    custom_rendered = []
    for idx, vista in enumerate(load_custom_vistas(args)):
        raw_name = str(vista.get("name", f"vista_{idx}"))
        safe = re.sub(r"[^0-9A-Za-z_\-\u4e00-\u9fff]+", "_", raw_name).strip("_") or f"vista_{idx}"
        fname = f"vista_{safe}.png"
        loc = Vector([float(x) for x in vista["location"][:3]])
        tgt = Vector([float(x) for x in vista["target"][:3]])
        cam_data.lens = float(vista.get("lens", 35.0))
        cam_obj.location = loc
        cam_obj.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        out_p = out_dir / fname
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(out_p))
        custom_rendered.append(str(out_p))

    print("RENDER_PREVIEW_SUMMARY=" + json.dumps({
        "out_dir": str(out_dir),
        "colored_applied": colored,
        "semi_transparent_applied": semi_applied,
        "focus": focus,
        "lighting": args.lighting,
        "sightline_adjustments": sightline_adjustments,
        "custom_vistas_rendered": len(custom_rendered),
        "bbox_size_m": [round(size.x, 2), round(size.y, 2), round(size.z, 2)],
        "files": rendered,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
