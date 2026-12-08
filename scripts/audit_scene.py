#!/usr/bin/env python3
"""Modular evaluated-mesh Blender diagnostic CLI for Miliastra 3D scenes.

Run inside headless Blender (single-line, PowerShell & Bash compatible):
  blender --background --python scripts/audit_scene.py -- --blend scene.blend --request city.request --checks integrity,grounding,coplanar --out report.json

Diagnostic output surfaces geometric candidates for human/visual review;
passing probes never replaces visual inspection of multi-angle renders.
"""
import argparse
import collections
import json
import os
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline_gia.offline_blend_extract import entity_local_matrix, matrix_error

VALID_CHECKS = {"integrity", "grounding", "coplanar", "clipping", "composition"}
WATER_KEYWORDS = (
    "水", "海", "湖", "瀑", "溪", "河", "泉", "浪", "潭", "涧", "渠",
    "water", "sea", "lake", "ocean", "waterfall", "cascade", "falls", "river", "stream", "foam", "spray", "canal",
)
WATER_TOKEN_RE = re.compile(r"(?:^|[_\-\s])fall(?:s)?(?:[_\-\s]|\d|$)", re.IGNORECASE)
STRUCTURAL_GROUND_KW = (
    "码头", "街面", "路面", "地面", "平台", "台基", "基座", "基梁", "沿边", "岸线",
    "岩石", "山石", "崖", "树", "松", "竹", "灌木", "屋脊", "屋檐", "墙",
    "pier", "dock", "wharf", "quay", "road", "street", "ground", "platform", "slab",
    "rock", "cliff", "tree", "pine", "bamboo", "shrub", "bush", "roof", "ridge", "eave", "wall",
)


def is_water_name(name: str) -> bool:
    low = name.lower()
    return any(k in low for k in WATER_KEYWORDS) or bool(WATER_TOKEN_RE.search(low))


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Modular Blender evaluated-mesh diagnostic for Miliastra 3D scenes.")
    ap.add_argument("--blend", required=True, help="Path to .blend file")
    ap.add_argument("--request", help="Optional path to companion scene request JSON (fails if path does not exist)")
    ap.add_argument("--host-dir", help="Optional resources/host dir containing miliastra_ugc")
    ap.add_argument("--library", help="Optional MILIASTRA_ASSET_LIBRARY_ROOT dir")
    ap.add_argument("--checks", default="integrity,grounding,coplanar", help="Comma-separated: integrity,grounding,coplanar,clipping,composition")
    ap.add_argument("--scene-scale", choices=("auto", "prop", "cottage", "town", "interior", "gameplay"), default="auto",
                    help="Composition audit scale preset (auto infers prop/cottage/town; use interior or gameplay explicitly)")
    ap.add_argument("--composition-goal", action="append", default=[],
                    choices=("landmark", "terraces", "ridge"),
                    help="Check an intended dominant skyline, stepped ground, or continuous ridge (repeatable)")
    ap.add_argument("--budget", type=int, default=0, help="Optional total item cap (0 = report counts only)")
    ap.add_argument("--export-mode", default="", help="Optional export mode override for round-trip check")
    ap.add_argument("--gap-threshold", type=float, default=0.25, help="Positive bottom-gap threshold in meters (default 0.25; use 0.02 for props)")
    ap.add_argument("--max-findings", type=int, default=30, help="Max findings saved per check (default 30)")
    ap.add_argument("--out", help="Optional JSON report output path (if omitted, prints top findings to stdout)")
    ap.add_argument("--expected-float", default="",
                    help="Designed floating/hanging parts: comma list of name prefixes, `id:<prefab_id>` tokens, or `@file.json` "
                         "({name_prefixes, prefab_ids, entity_ids}). `<request>.expected_float.json` (written by scene_builder float_ok=True) is auto-loaded.")
    ap.add_argument("--fail-on-unexpected", action="store_true", help="Exit 3 when unexpected full-float candidates remain")
    ap.add_argument("--ground-z", type=float, default=0.0, help="World ground plane: entities with no support whose bottom is at/under it count as grounded (default 0.0)")
    ap.add_argument("--no-world-ground", action="store_true", help="Report unsupported bottoms even at/under the ground plane")
    ap.add_argument("--no-plugin", action="store_true", help="Do not import miliastra_ugc; verify scene objects and transforms against the request and snapshot")
    ap.add_argument("--allow-primitives", action="store_true", help="Suppress excessive_primitives warnings (e.g. for intentional 2D pixel art or primitive props)")
    return ap.parse_args(argv)


def try_load_miliastra(host_dir: str | None, lib_dir: str | None):
    if lib_dir:
        os.environ["MILIASTRA_ASSET_LIBRARY_ROOT"] = lib_dir
    if host_dir and host_dir not in sys.path:
        sys.path.insert(0, host_dir)
    try:
        import miliastra_ugc
        if not hasattr(bpy.types.Scene, "miliastra_ugc") and hasattr(miliastra_ugc, "register"):
            miliastra_ugc.register()
        return miliastra_ugc, None
    except Exception as exc:
        return None, str(exc)


def root_entity_key(obj):
    """Group mesh parts by numeric GIL ID, or by Blender object name without one."""
    cur = obj
    while cur is not None:
        entity_id = cur.get("gil_entity_id")
        if isinstance(entity_id, (int, str)):
            try:
                return int(entity_id), cur.name
            except ValueError:
                pass
        cur = cur.parent
    return obj.name, obj.name


def extract_evaluated_meshes(scene):
    """Build per-entity world-space triangles via Blender's evaluated depsgraph."""
    deps = bpy.context.evaluated_depsgraph_get()
    ent_verts = collections.defaultdict(list)
    ent_faces = collections.defaultdict(list)
    ent_names = {}

    for inst in deps.object_instances:
        obj = inst.object
        if obj.type != "MESH" or obj.hide_viewport or obj.hide_render:
            continue
        owner = inst.parent if inst.is_instance and inst.parent else obj
        key, name = root_entity_key(owner)
        ent_names[key] = name
        try:
            mesh = obj.to_mesh()
        except Exception:
            continue
        if not mesh or not mesh.polygons:
            obj.to_mesh_clear()
            continue
        mesh.calc_loop_triangles()
        mw = inst.matrix_world
        verts = ent_verts[key]
        faces = ent_faces[key]
        base = len(verts)
        verts.extend([mw @ v.co for v in mesh.vertices])
        for tri in mesh.loop_triangles:
            faces.append((base + tri.vertices[0], base + tri.vertices[1], base + tri.vertices[2]))
        obj.to_mesh_clear()

    return ent_verts, ent_faces, ent_names


def resolve_export_modes(args, saved, scene):
    """Candidate export modes in priority order: --export-mode > request field > scene property > probe both."""
    if args.export_mode:
        return [(args.export_mode, "cli")]
    cands = []
    for mode, src in ((saved.get("export_mode"), "request"),
                      (getattr(getattr(scene, "miliastra_ugc", None), "export_mode", None), "scene"),
                      ("unlimited", "probe"), ("classic", "probe")):
        if mode in ("classic", "unlimited") and mode not in [m for m, _ in cands]:
            cands.append((mode, src))
    return cands


def load_expected_float(args):
    """Return rule dict {name_prefixes, prefab_ids, entity_ids} from CLI + request sidecar."""
    rules = {"name_prefixes": [], "prefab_ids": set(), "entity_ids": set()}

    def merge(d):
        rules["name_prefixes"] += list(d.get("name_prefixes", []))
        rules["prefab_ids"] |= {int(x) for x in d.get("prefab_ids", [])}
        rules["entity_ids"] |= {int(x) for x in d.get("entity_ids", [])}

    for tok in [t.strip() for t in args.expected_float.split(",") if t.strip()]:
        if tok.startswith("@"):
            merge(json.loads(Path(tok[1:]).read_text(encoding="utf-8")))
        elif tok.startswith("id:"):
            rules["prefab_ids"].add(int(tok[3:]))
        else:
            rules["name_prefixes"].append(tok)
    if args.request:
        side = Path(args.request).with_name(Path(args.request).name + ".expected_float.json")
        if side.is_file():
            merge(json.loads(side.read_text(encoding="utf-8")))
    return rules


def request_meta(args):
    if not args.request:
        return {}
    saved = json.loads(Path(args.request).read_bytes())
    return {int(e["entity_id"]): (e.get("prefab_id"), e.get("name", "")) for e in saved.get("entities", [])}


def request_yaws(args):
    if not args.request:
        return {}
    saved = json.loads(Path(args.request).read_bytes())
    return {int(e["entity_id"]): float((e.get("rotation") or {}).get("y", 0.0) or 0.0) for e in saved.get("entities", [])}


def cluster_name(name: str) -> str:
    return re.sub(r"[\s_\-]*\d+$", "", name) or name


def expected_float_rule(key, name, prefab_id, rules):
    if key in rules["entity_ids"]:
        return "entity_id"
    if prefab_id is not None and int(prefab_id) in rules["prefab_ids"]:
        return f"prefab_id:{prefab_id}"
    for prefix in rules["name_prefixes"]:
        if name.startswith(prefix):
            return f"name_prefix:{prefix}"
    return None


def annotate_and_cluster(rows, meta, rules):
    """Tag rows expected/unexpected and return (rows, clusters sorted by count). Works on the FULL list."""
    clusters: dict[str, dict] = {}
    for r in rows:
        key = r["key"]
        pid, _nm = meta.get(key, (None, r["name"]))
        rule = expected_float_rule(key, r["name"], pid, rules)
        r["key"] = str(key)
        r["prefab_id"] = pid
        r["expected"] = rule is not None
        r["rule"] = rule
        c = clusters.setdefault(cluster_name(r["name"]), {
            "cluster": cluster_name(r["name"]), "count": 0, "expected": 0, "prefab_ids": set(),
            "bottom_z_min": r["bottom_z"], "bottom_z_max": r["bottom_z"], "support_kinds": set(), "sample_keys": [],
        })
        c["count"] += 1
        c["expected"] += 1 if rule else 0
        if pid is not None:
            c["prefab_ids"].add(int(pid))
        c["bottom_z_min"] = min(c["bottom_z_min"], r["bottom_z"])
        c["bottom_z_max"] = max(c["bottom_z_max"], r["bottom_z"])
        c["support_kinds"].update(r.get("support_kinds", []))
        if len(c["sample_keys"]) < 3:
            c["sample_keys"].append(r["key"])
    out = []
    for c in clusters.values():
        c["prefab_ids"] = sorted(c["prefab_ids"])
        c["support_kinds"] = sorted(c["support_kinds"])
        c["unexpected"] = c["count"] - c["expected"]
        out.append(c)
    out.sort(key=lambda c: (-c["unexpected"], -c["count"]))
    return rows, out


def check_snapshot_roundtrip(scene, saved, snapshot):
    entities = {e["entity_id"]: e for e in saved["entities"]}
    roots = [obj for obj in scene.objects if obj.get("gil_roundtrip_role") == "entity_root"]
    root_ids = {obj.get("gil_entity_id") for obj in roots}
    ids_match = len(root_ids) == len(roots) == len(entities) == len(saved["entities"]) and root_ids == entities.keys()
    max_pos = max_matrix = 0.0
    changed = []
    for obj in roots:
        entity = entities.get(obj.get("gil_entity_id"))
        if entity is None:
            continue
        expected = entity_local_matrix(entity)
        actual = obj.matrix_local
        error = matrix_error(expected, actual)
        max_matrix = max(max_matrix, error)
        max_pos = max(max_pos, (expected.translation - actual.translation).length)
        parent_id = entity.get("gia_parent_id")
        parent_matches = (obj.parent is None if parent_id is None else
                          obj.parent is not None and obj.parent.get("gil_entity_id") == parent_id)
        if (error > 0.0001 or not parent_matches or obj.get("gia_parent_id") != parent_id
                or obj.get("gil_prefab_id") != entity.get("prefab_id")
                or obj.get("gil_entity_name") != entity.get("name")):
            changed.append(entity["entity_id"])
    snapshot_equal = saved == snapshot
    matches = snapshot_equal and ids_match and not changed
    return {
        "status": "verified" if matches else "mismatch",
        "source": "embedded_snapshot_plugin_free",
        "ids_match": ids_match,
        "snapshot_equal": snapshot_equal,
        "environments_match": saved.get("environments") == snapshot.get("environments"),
        "max_pos_err": round(max_pos, 6),
        "max_matrix_err": round(max_matrix, 6),
        "changed_entity_count": len(changed),
        "changed_entity_sample": changed[:10],
        "exact_equal": matches,
    }


def check_integrity(scene, args, ugc_mod, ugc_err):
    unpacked = [img.name for img in bpy.data.images if img.packed_file is None and img.filepath]
    out = {
        "unpacked_images": len(unpacked),
        "unpacked_sample": unpacked[:10],
        "roundtrip": {"status": "skipped", "reason": "no --request provided"},
    }
    if args.request:
        req_p = Path(args.request)
        saved = json.loads(req_p.read_bytes())
        counts = {k: len(saved.get(k, [])) for k in ("entities", "environments", "lights", "terrains") if isinstance(saved.get(k), list)}
        total = sum(counts.values())
        out["request_counts"] = counts
        out["request_total_sum"] = total
        out["count_note"] = "Sum of entities+environments+lights+terrains; confirm exact billable formula with your target exporter."
        ents = saved.get("entities", [])
        integrity_warnings = []
        if ents:
            prim_cnt = sum(1 for e in ents if 10009001 <= int(e.get("prefab_id", 0)) <= 10009009)
            prim_ratio = round(prim_cnt / len(ents), 3)
            unique_prefabs = len({int(e.get("prefab_id", 0)) for e in ents})
            out["primitive_count"] = prim_cnt
            out["primitive_ratio"] = prim_ratio
            out["unique_prefab_count"] = unique_prefabs
            if prim_ratio > 0.60 and len(ents) >= 30:
                msg = (
                    f"{prim_ratio:.0%} of entities are basic primitives (10009001-10009009); "
                    "for architectural/landscape scenes, prefer official prefabs over stacked boxes/cylinders."
                )
                out["primitive_note"] = msg
                if not getattr(args, "allow_primitives", False):
                    integrity_warnings.append({"code": "excessive_primitives", "message": msg})
        if args.budget > 0:
            out["within_budget"] = total <= args.budget
            util = round(total / args.budget, 3)
            out["budget_utilization"] = util
            if total > args.budget:
                integrity_warnings.append({"code": "budget_exceeded", "message": f"{total} items exceed the cap of {args.budget}."})
        if integrity_warnings:
            out["warnings"] = integrity_warnings
        text_name = scene.get("miliastra_ugc_scene_text_name")
        if ugc_mod is None and isinstance(text_name, str) and text_name in bpy.data.texts:
            snap = json.loads(bpy.data.texts[text_name].as_string())
            out["roundtrip"] = check_snapshot_roundtrip(scene, saved, snap)
        elif ugc_mod is None:
            out["roundtrip"] = {"status": "skipped", "reason": f"miliastra_ugc_unavailable: {ugc_err}"}
        else:
            try:
                from miliastra_ugc.scene import load_base_scene, transform_rows
                from miliastra_ugc.runtime import build_gia_export_payload

                modes = resolve_export_modes(args, saved, scene)
                s_map = {int(e["entity_id"]): e for e in saved.get("entities", [])}
                base_scene, rows = load_base_scene(scene), transform_rows(scene)
                tried, rebuilt, mode, mode_src = [], None, None, None
                for mode_try, src in modes:
                    rebuilt_try = json.loads(build_gia_export_payload(base_scene, rows, export_mode=mode_try))
                    equal = saved == rebuilt_try
                    tried.append({"mode": mode_try, "source": src, "exact_equal": equal})
                    if rebuilt is None or equal:
                        rebuilt, mode, mode_src = rebuilt_try, mode_try, src
                    if equal:
                        break
                r_map = {int(e["entity_id"]): e for e in rebuilt.get("entities", [])}
                max_pos = 0.0
                for eid in set(s_map) & set(r_map):
                    sp, rp = s_map[eid].get("position", {}), r_map[eid].get("position", {})
                    d = sum((float(sp.get(k, 0)) - float(rp.get(k, 0))) ** 2 for k in ("x", "y", "z")) ** 0.5
                    if d > max_pos:
                        max_pos = d
                out["roundtrip"] = {
                    "status": "verified" if (saved == rebuilt and set(s_map) == set(r_map)) else "mismatch",
                    "export_mode": mode,
                    "export_mode_source": mode_src,
                    "modes_tried": tried,
                    "ids_match": set(s_map) == set(r_map),
                    "environments_match": saved.get("environments") == rebuilt.get("environments"),
                    "max_pos_err": round(max_pos, 6),
                    "exact_equal": saved == rebuilt,
                }
            except Exception as exc:
                out["roundtrip"] = {"status": "error", "error": str(exc)}
    return out


def cluster_bottom_vertices(verts, z_min: float, max_pts: int = 9):
    """Select real lowest mesh vertices (within 0.05m of z_min) deduplicated on a 0.2m XY grid."""
    cells = {}
    for v in verts:
        if v.z <= z_min + 0.05:
            cell = (round(v.x / 0.20), round(v.y / 0.20))
            prev = cells.get(cell)
            if prev is None or v.z < prev.z:
                cells[cell] = v
    pts = list(cells.values())
    if len(pts) <= max_pts:
        return pts
    # Keep spread across extreme corners + centroid-nearest points
    pts.sort(key=lambda p: (p.x, p.y))
    step = max(1, len(pts) // max_pts)
    selected = pts[::step][:max_pts]
    return selected


def classify_support(name: str) -> str:
    return "water" if is_water_name(name) else "solid"


def check_grounding(ent_verts, ent_faces, ent_names, gap_threshold: float, max_findings: int, meta=None, rules=None, ground_z=0.0):
    """True bottom-vertex downward BVH probe starting below overhead spans."""
    g_verts, g_faces, face_owner = [], [], []
    bboxes = {}
    for key, verts in ent_verts.items():
        faces = ent_faces[key]
        if not verts or not faces:
            continue
        base = len(g_verts)
        g_verts.extend(verts)
        for f in faces:
            # Support surfaces must face up. Down-facing faces (the entity's own bottom, overhead girders) are
            # excluded, which also removes the coplanar tie that made objects resting flush on a slab read as floating.
            v0, v1, v2 = verts[f[0]], verts[f[1]], verts[f[2]]
            n = (v1 - v0).cross(v2 - v0)
            if n.length > 1e-12 and n.z / n.length > 0.1:
                g_faces.append((base + f[0], base + f[1], base + f[2]))
                face_owner.append(key)
        xs = [v.x for v in verts]
        ys = [v.y for v in verts]
        zs = [v.z for v in verts]
        bboxes[key] = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

    if not g_faces:
        return {"checked_entities": 0, "skipped_macro_entities": 0, "full_float_candidates": [], "partial_overhang_candidates": []}

    bvh = BVHTree.FromPolygons(g_verts, g_faces)
    down = Vector((0.0, 0.0, -1.0))
    full_floats = []
    overhangs = []
    skipped_macro = 0
    world_ground = 0

    for key, (x0, x1, y0, y1, z0, z1) in bboxes.items():
        w, d, h = x1 - x0, y1 - y0, z1 - z0
        if max(w, d) > 80.0 or h < 0.05:
            skipped_macro += 1
            continue
        raw_pts = cluster_bottom_vertices(ent_verts[key], z0, max_pts=8)
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        inset = min(0.015, 0.1 * min(w, d)) if (w > 0.05 and d > 0.05) else 0.0
        sample_pts = []
        for pt in raw_pts:
            if inset > 0.0:
                dx, dy = cx - pt.x, cy - pt.y
                dist = (dx * dx + dy * dy) ** 0.5
                if dist > inset:
                    pt = Vector((pt.x + dx / dist * inset, pt.y + dy / dist * inset, pt.z))
            sample_pts.append(pt)
        sample_pts.append(Vector((cx, cy, z0)))
        gaps = []
        support_kinds = set()
        hits_names = set()
        for sp in sample_pts:
            origin = Vector((sp.x, sp.y, sp.z + 0.05))
            gap = None
            for _ in range(16):
                loc, _norm, fidx, _dist = bvh.ray_cast(origin, down, 50.0)
                if loc is None:
                    break
                owner = face_owner[fidx]
                if owner == key:
                    origin = loc + Vector((0.0, 0.0, -1e-4))
                    continue
                gap = sp.z - loc.z
                sname = ent_names.get(owner, str(owner))
                hits_names.add(sname)
                support_kinds.add(classify_support(sname))
                break
            gaps.append(gap)

        valid = [g for g in gaps if g is not None]
        miss_cnt = sum(1 for g in gaps if g is None)
        if not valid and ground_z is not None and z0 <= ground_z + 0.05:
            world_ground += 1  # nothing below and at/under the world ground plane: resting on the world, not floating
            continue
        if not valid:
            full_floats.append({
                "key": key, "name": ent_names.get(key, str(key)),
                "bottom_z": round(z0, 3), "samples": len(sample_pts), "missing_support_pts": miss_cnt,
                "min_gap": None, "max_gap": None, "support_kinds": ["none"],
            })
        elif min(valid) > gap_threshold:
            full_floats.append({
                "key": key, "name": ent_names.get(key, str(key)),
                "bottom_z": round(z0, 3), "samples": len(sample_pts), "missing_support_pts": miss_cnt,
                "min_gap": round(min(valid), 3), "max_gap": round(max(valid), 3),
                "support_kinds": sorted(support_kinds), "support_below": sorted(hits_names)[:3],
            })
        elif max(valid) > gap_threshold or miss_cnt > 0:
            overhangs.append({
                "key": key, "name": ent_names.get(key, str(key)),
                "bottom_z": round(z0, 3), "samples": len(sample_pts), "missing_support_pts": miss_cnt,
                "min_gap": round(min(valid), 3), "max_gap": round(max(valid), 3),
                "support_kinds": sorted(support_kinds), "support_below": sorted(hits_names)[:3],
            })

    full_floats.sort(key=lambda r: (r["min_gap"] is not None, -(r["min_gap"] or 999.0)))
    overhangs.sort(key=lambda r: (-r["missing_support_pts"], -(r["max_gap"] or 0.0)))
    meta = meta or {}
    rules = rules or {"name_prefixes": [], "prefab_ids": set(), "entity_ids": set()}
    full_floats, full_clusters = annotate_and_cluster(full_floats, meta, rules)
    overhangs, over_clusters = annotate_and_cluster(overhangs, meta, rules)
    # unexpected first, so --max-findings never hides a real defect behind designed floats
    full_floats.sort(key=lambda r: r["expected"])
    overhangs.sort(key=lambda r: r["expected"])
    unexpected_full = sum(1 for r in full_floats if not r["expected"])
    unexpected_over = sum(1 for r in overhangs if not r["expected"])
    expected_full = len(full_floats) - unexpected_full
    expected_over = len(overhangs) - unexpected_over
    checked_cnt = max(len(bboxes) - skipped_macro, 1)
    expected_matched_total = expected_full + expected_over
    expected_declared_ids = len(rules["entity_ids"])
    expected_float_ratio = round(max(expected_matched_total, expected_declared_ids) / checked_cnt, 3)
    suspicious_expected = [
        r for r in (full_floats + overhangs)
        if r["expected"] and any(k in r["name"].lower() for k in STRUCTURAL_GROUND_KW)
    ]
    grounding_warnings = []
    if expected_float_ratio > 0.15 and max(expected_matched_total, expected_declared_ids) >= 5:
        grounding_warnings.append({
            "code": "excessive_expected_float",
            "message": (
                f"{max(expected_matched_total, expected_declared_ids)}/{checked_cnt} ({expected_float_ratio:.0%}) "
                "entities are exempted via expected_float/float_ok (> 15%). Auto-tagging is an unverified author "
                "declaration—not manual inspection—and can mask real floating props/structures."
            ),
        })
    if len(suspicious_expected) >= 3:
        grounding_warnings.append({
            "code": "structural_expected_float",
            "message": (
                f"{len(suspicious_expected)} exempted float/overhang entities have grounded structural or terrain names "
                f"(e.g. {', '.join(r['name'] for r in suspicious_expected[:4])}). Fix real support instead of mass-exempting."
            ),
        })
    return {
        "note": (
            f"Real bottom-vertex BVH probe (up to 9 clustered foot/bottom vertices per entity, gap_threshold={gap_threshold}m). "
            "Starts below overhead spans; verify candidates visually. Clusters cover ALL candidates; candidate lists are "
            "truncated to --max-findings with unexpected entries first."
        ),
        "checked_entities": len(bboxes) - skipped_macro,
        "skipped_macro_entities": skipped_macro,
        "world_ground_entities": world_ground,
        "full_float_count": len(full_floats),
        "partial_overhang_count": len(overhangs),
        "expected_full_float_count": expected_full,
        "expected_partial_overhang_count": expected_over,
        "unexpected_full_float_count": unexpected_full,
        "unexpected_partial_overhang_count": unexpected_over,
        "expected_float_ratio": expected_float_ratio,
        "suspicious_expected_float_count": len(suspicious_expected),
        "warnings": grounding_warnings,
        "expected_rules": {"name_prefixes": rules["name_prefixes"], "prefab_ids": sorted(rules["prefab_ids"]),
                           "entity_ids": expected_declared_ids},
        "full_float_clusters": full_clusters[:60],
        "partial_overhang_clusters": over_clusters[:60],
        "full_float_candidates": full_floats[:max_findings],
        "partial_overhang_candidates": overhangs[:max_findings],
    }


def check_coplanar(ent_verts, ent_faces, ent_names, max_findings: int):
    """Fast horizontal-slab AABB pre-filter for near-coplanar upward surfaces visible from +1.55m eye height."""
    up_boxes = []
    g_verts, g_faces, face_owner = [], [], []
    for key, verts in ent_verts.items():
        faces = ent_faces[key]
        if not verts or not faces:
            continue
        base = len(g_verts)
        g_verts.extend(verts)
        up_pts = []
        for f in faces:
            v0, v1, v2 = verts[f[0]], verts[f[1]], verts[f[2]]
            g_faces.append((base + f[0], base + f[1], base + f[2]))
            face_owner.append(key)
            n = (v1 - v0).cross(v2 - v0)
            if n.length > 1e-8 and (n.z / n.length) > 0.85:
                up_pts.extend((v0, v1, v2))
        if up_pts:
            xs = [p.x for p in up_pts]
            ys = [p.y for p in up_pts]
            zs = [p.z for p in up_pts]
            area = (max(xs) - min(xs)) * (max(ys) - min(ys))
            if area >= 1.0 and (max(zs) - min(zs)) <= 0.15:
                up_boxes.append((key, min(xs), max(xs), min(ys), max(ys), max(zs)))

    bvh = BVHTree.FromPolygons(g_verts, g_faces) if g_faces else None
    down = Vector((0.0, 0.0, -1.0))
    pairs = []
    for i in range(len(up_boxes)):
        ka, ax0, ax1, ay0, ay1, az = up_boxes[i]
        for j in range(i + 1, len(up_boxes)):
            kb, bx0, bx1, by0, by1, bz = up_boxes[j]
            dz = abs(az - bz)
            if dz > 0.012:
                continue
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > 0.35 and oy > 0.35 and (ox * oy) >= 0.5:
                cx = (max(ax0, bx0) + min(ax1, bx1)) * 0.5
                cy = (max(ay0, by0) + min(ay1, by1)) * 0.5
                visible = True
                if bvh is not None:
                    loc, _, fidx, _ = bvh.ray_cast(Vector((cx, cy, max(az, bz) + 1.55)), down, 2.0)
                    if loc is not None and face_owner[fidx] not in (ka, kb) and loc.z > max(az, bz) + 0.03:
                        visible = False
                if visible:
                    pairs.append({
                        "a": [str(ka), ent_names.get(ka, str(ka))],
                        "b": [str(kb), ent_names.get(kb, str(kb))],
                        "dz": round(dz, 5),
                        "aabb_overlap_xy_m2": round(ox * oy, 3),
                        "sample_xyz": [round(cx, 2), round(cy, 2), round(max(az, bz), 2)],
                    })

    pairs.sort(key=lambda r: (-r["aabb_overlap_xy_m2"], r["dz"]))
    return {
        "note": (
            "Horizontal-slab AABB pre-filter (upward normal.z > 0.85, z_span <= 0.15m, dz <= 0.012m) "
            "visible from +1.55m eye height. Not exact 2D triangle clipping; may miss tilted ramps or over-flag concave shapes."
        ),
        "candidate_count": len(pairs),
        "coplanar_candidates": pairs[:max_findings],
    }


CLIPPING_SEMANTICS = {
    "railing": ("栏", "护栏", "围栏", "rail", "balustrade", "fence"),
    "lantern": ("灯笼", "石灯", "路灯", "壁灯", "lantern", "lamp"),
    "rock": ("山石", "岩石", "景石", "巨石", "石块", "rock", "boulder"),
    "foliage": ("竹", "树", "松", "柏", "灌木", "tree", "pine", "bamboo", "bush", "foliage"),
    "furniture": ("绘马", "架", "桌", "椅", "凳", "摊", "柜", "花盆", "盆景", "rack", "ema", "table", "chair", "bench", "stall", "planter"),
    "window_door": ("窗", "门", "window", "door"),
    "sign_awning": ("招牌", "雨棚", "遮阳", "门帘", "匾", "sign", "awning", "curtain", "plaque"),
    "roof": ("屋顶", "瓦顶", "亭顶", "坡顶", "roof", "eave"),
    "wall": ("墙", "山墙", "wall", "gable"),
}


def _semantic_cats(name: str) -> set[str]:
    low = name.lower()
    return {cat for cat, kws in CLIPPING_SEMANTICS.items() if any(k in low for k in kws)}


def _clip_rule(cats_a: set[str], cats_b: set[str]) -> str | None:
    if ("railing" in cats_a and cats_b & {"lantern", "rock", "foliage", "furniture"}) or (
        "railing" in cats_b and cats_a & {"lantern", "rock", "foliage", "furniture"}
    ):
        return "prop_or_rock_into_railing"
    if ("lantern" in cats_a and cats_b & {"furniture", "sign_awning"}) or (
        "lantern" in cats_b and cats_a & {"furniture", "sign_awning"}
    ):
        return "lantern_into_prop_or_sign"
    if ("window_door" in cats_a and cats_b & {"sign_awning", "foliage"}) or (
        "window_door" in cats_b and cats_a & {"sign_awning", "foliage"}
    ):
        return "sign_awning_or_foliage_blocking_opening"
    if ("roof" in cats_a and "foliage" in cats_b) or ("roof" in cats_b and "foliage" in cats_a):
        return "foliage_into_roof"
    if ("roof" in cats_a and "wall" in cats_b) or ("roof" in cats_b and "wall" in cats_a):
        return "wall_protruding_through_roof"
    return None


def check_clipping(ent_verts, ent_faces, ent_names, max_findings: int):
    """Semantic BVH mesh-overlap detector for prop/rock/foliage/wall clipping."""
    bboxes = {}
    cats = {}
    for key, verts in ent_verts.items():
        faces = ent_faces[key]
        if not verts or not faces:
            continue
        xs = [v.x for v in verts]
        ys = [v.y for v in verts]
        zs = [v.z for v in verts]
        x0, x1, y0, y1, z0, z1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
        if max(x1 - x0, y1 - y0) > 80.0:
            continue
        c = _semantic_cats(ent_names.get(key, str(key)))
        if not c:
            continue
        bboxes[key] = (x0, x1, y0, y1, z0, z1)
        cats[key] = c

    keys = sorted(bboxes, key=str)
    bvhs = {}

    def get_bvh(k):
        b = bvhs.get(k)
        if b is None:
            b = BVHTree.FromPolygons(ent_verts[k], ent_faces[k])
            bvhs[k] = b
        return b

    findings = []
    for i in range(len(keys)):
        ka = keys[i]
        ax0, ax1, ay0, ay1, az0, az1 = bboxes[ka]
        ca = cats[ka]
        for j in range(i + 1, len(keys)):
            kb = keys[j]
            rule = _clip_rule(ca, cats[kb])
            if not rule:
                continue
            bx0, bx1, by0, by1, bz0, bz1 = bboxes[kb]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            oz = min(az1, bz1) - max(az0, bz0)
            if ox < 0.08 or oy < 0.08 or oz < 0.08 or (ox * oy * oz) < 0.015:
                continue

            if rule == "wall_protruding_through_roof":
                roof_k = ka if "roof" in ca else kb
                wall_k = kb if roof_k == ka else ka
                roof_z0 = bboxes[roof_k][4]
                wall_z1 = bboxes[wall_k][5]
                if wall_z1 <= roof_z0 + 0.20:
                    continue

            hits = get_bvh(ka).overlap(get_bvh(kb))
            if rule == "wall_protruding_through_roof" and hits:
                roof_k = ka if "roof" in ca else kb
                roof_z0 = bboxes[roof_k][4]
                r_verts = ent_verts[roof_k]
                r_faces = ent_faces[roof_k]
                upper_hits = []
                for pair in hits:
                    r_fidx = pair[0] if roof_k == ka else pair[1]
                    f = r_faces[r_fidx]
                    cz = (r_verts[f[0]].z + r_verts[f[1]].z + r_verts[f[2]].z) / 3.0
                    if cz > roof_z0 + 0.15:
                        upper_hits.append(pair)
                hits = upper_hits

            if len(hits) >= 2:
                findings.append({
                    "rule": rule,
                    "a": [str(ka), ent_names.get(ka, str(ka))],
                    "b": [str(kb), ent_names.get(kb, str(kb))],
                    "overlap_xyz": [round(ox, 2), round(oy, 2), round(oz, 2)],
                    "overlap_m3": round(ox * oy * oz, 3),
                    "tri_hits": len(hits),
                })

    findings.sort(key=lambda r: (-r["overlap_m3"], -r["tri_hits"]))
    return {
        "note": (
            "Semantic BVH mesh-overlap detector across railings, props, rocks, foliage, openings, walls, and roofs "
            "(overlap >= 0.015 m^3, >= 2 intersecting triangle pairs)."
        ),
        "candidate_count": len(findings),
        "clipping_candidates": findings[:max_findings],
    }


def check_composition(ent_verts, ent_names, meta=None, yaws=None, rules=None, scene_scale="auto", max_findings=30, allow_primitives=False, composition_goals=()):
    """Macro composition diagnostics: clone-army grids, repeated building prefabs, flat skylines, single flat tiers, living-detail sparsity, broken cliffs, primitive stacking."""
    meta = meta or {}
    yaws = yaws or {}
    rules = rules or {"name_prefixes": [], "prefab_ids": set(), "entity_ids": set()}

    ground_flat_kw = ("地面", "地基", "地板", "广场", "路面", "街道", "道路", "台基", "ground", "floor", "plaza", "road", "street", "terrain", "platform", "slab", "apron", "courtyard")
    structural_skip_kw = (
        "栏", "柱", "梁", "椽", "瓦", "门框", "窗", "阶", "梯", "堤", "坝", "码头", "栈桥", "航道", "水渠", "拱",
        "rail", "pillar", "column", "beam", "rafter", "tile", "frame", "stair", "step", "plank", "fence", "post",
        "bridge", "pier", "dock", "wharf", "quay", "seawall", "aqueduct", "viaduct", "dam", "sluice", "arch",
    )
    detail_kw = (
        "灯", "树", "花", "草", "竹", "藤", "松", "伞", "棚", "摊", "船", "舟", "旗", "幡", "牌坊",
        "匾", "桥", "栈", "桶", "箱", "桌", "椅", "狮", "盆", "罐", "井", "车", "货", "钟", "鼓",
        "lantern", "lamp", "tree", "pine", "bamboo", "flower", "grass", "vine", "shrub", "bush",
        "stall", "awning", "canopy", "boat", "ship", "flag", "banner", "arch", "gate", "bridge",
        "pier", "barrel", "crate", "cart", "table", "chair", "sign", "pot", "well", "bell", "statue",
    )
    foliage_kw = ("树", "花", "草", "竹", "松", "藤", "灌木", "tree", "pine", "bamboo", "flower", "grass", "vine", "shrub", "bush")
    backdrop_kw = ("山", "崖", "峰", "石", "岩", "rock", "cliff", "mountain", "peak", "ridge", "crag", "boulder")

    boxes = []
    for key, verts in ent_verts.items():
        if not verts:
            continue
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        zs = [v[2] for v in verts]
        lo = (min(xs), min(ys), min(zs))
        hi = (max(xs), max(ys), max(zs))
        sx, sy, sz = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
        name = ent_names.get(key, str(key))
        lname = name.lower()
        pid, _ = meta.get(key, (None, name))
        is_water = is_water_name(name)
        is_ground = any(k in lname for k in ground_flat_kw)
        is_backdrop = (not is_water) and any(k in lname for k in backdrop_kw)
        is_foliage = any(k in lname for k in foliage_kw)
        is_detail = (not is_water) and (is_foliage or any(k in lname for k in detail_kw))
        is_expected_float = expected_float_rule(key, name, pid, rules) is not None
        boxes.append({
            "key": key, "name": name, "lname": lname, "pid": pid,
            "yaw": float(yaws.get(key, 0.0)),
            "lo": lo, "hi": hi,
            "cx": (lo[0] + hi[0]) * 0.5, "cy": (lo[1] + hi[1]) * 0.5,
            "sx": sx, "sy": sy, "sz": sz, "footprint": sx * sy,
            "is_water": is_water, "is_ground": is_ground, "is_backdrop": is_backdrop,
            "is_foliage": is_foliage, "is_detail": is_detail, "is_expected_float": is_expected_float,
        })

    if not boxes:
        return {"scene_scale": "prop", "total_entities": 0, "warning_count": 0, "warnings": []}

    s_lo_x = min(b["lo"][0] for b in boxes)
    s_hi_x = max(b["hi"][0] for b in boxes)
    s_lo_y = min(b["lo"][1] for b in boxes)
    s_hi_y = max(b["hi"][1] for b in boxes)
    scene_span = max(s_hi_x - s_lo_x, s_hi_y - s_lo_y)

    if scene_scale == "auto":
        if scene_span < 12.0 and len(boxes) <= 45:
            eff_scale = "prop"
        elif scene_span < 28.0:
            eff_scale = "cottage"
        else:
            eff_scale = "town"
    else:
        eff_scale = scene_scale

    # 1. Clone-army check: repeated volumetric architectural/building blocks aligned orthogonally
    clone_groups = collections.defaultdict(list)
    for b in boxes:
        if b["is_water"] or b["is_ground"] or b["is_backdrop"] or b["is_foliage"]:
            continue
        if any(k in b["lname"] for k in structural_skip_kw):
            continue
        if min(b["sx"], b["sy"]) >= 1.2 and b["footprint"] >= 4.0 and b["sz"] >= 1.8:
            dims = tuple(sorted((round(b["sx"], 1), round(b["sy"], 1))))
            sig = (int(b["pid"]) if b["pid"] is not None else 0, dims[0], dims[1], round(b["sz"], 1))
            clone_groups[sig].append(b)

    clone_clusters = []
    for sig, grp in clone_groups.items():
        if len(grp) < 4:
            continue
        cells = {(round(b["cx"] / 2.5), round(b["cy"] / 2.5)) for b in grp}
        if len(cells) < 4:
            continue
        ortho = sum(1 for b in grp if min(abs(b["yaw"] % 90.0), 90.0 - abs(b["yaw"] % 90.0)) < 5.0)
        ortho_pct = round(100.0 * ortho / len(grp), 1)
        clone_clusters.append({
            "prefab_id": sig[0],
            "size_m": [sig[1], sig[2], sig[3]],
            "count": len(grp),
            "aligned_orthogonal_pct": ortho_pct,
            "sample_names": [b["name"] for b in grp[:5]],
        })
    clone_clusters.sort(key=lambda c: -c["count"])

    # 1b. Building prefab reuse: the same official building prefab repeated regardless of yaw, scale or alignment.
    modular_part_kw = ("墙", "屋顶", "檐", "wall", "roof", "eave")
    building_reuse = collections.defaultdict(list)
    for b in boxes:
        if b["pid"] is None or 10009001 <= int(b["pid"]) <= 10009009:
            continue
        if b["is_water"] or b["is_ground"] or b["is_backdrop"] or b["is_foliage"] or b["is_detail"]:
            continue
        if any(k in b["lname"] for k in structural_skip_kw + modular_part_kw):
            continue
        if min(b["sx"], b["sy"]) >= 1.2 and b["footprint"] >= 4.0 and b["sz"] >= 1.8:
            building_reuse[int(b["pid"])].append(b)
    building_instances = sum(len(g) for g in building_reuse.values())
    building_variety = round(len(building_reuse) / building_instances, 3) if building_instances else None
    reused_buildings = sorted(
        ({"prefab_id": pid, "count": len(g), "sample_names": [b["name"] for b in g[:5]]}
         for pid, g in building_reuse.items() if len(g) >= 3),
        key=lambda c: -c["count"],
    )

    # 2. Skyline ratio check: max architectural roofline vs median roofline
    solid_non_water = [b for b in boxes if not b["is_water"]]
    base_z = min((b["lo"][2] for b in solid_non_water), default=0.0)
    arch_tops = sorted(
        b["hi"][2] - base_z
        for b in solid_non_water
        if not b["is_backdrop"] and not b["is_foliage"] and not b["is_ground"] and b["sz"] >= 1.2
    )
    all_tops = sorted(b["hi"][2] - base_z for b in solid_non_water if b["sz"] >= 1.0)
    skyline_ratio = None
    arch_max_h = round(arch_tops[-1], 2) if arch_tops else (round(all_tops[-1], 2) if all_tops else 0.0)
    arch_med_h = round(arch_tops[len(arch_tops) // 2], 2) if arch_tops else (round(all_tops[len(all_tops) // 2], 2) if all_tops else 0.0)
    if arch_tops and arch_med_h > 0.5:
        skyline_ratio = round(arch_max_h / arch_med_h, 2)
    elif all_tops and all_tops[len(all_tops) // 2] > 0.5:
        skyline_ratio = round(all_tops[-1] / all_tops[len(all_tops) // 2], 2)

    # 3. Terrace elevation tiers: significant distinct ground/walkable base Z bands (>= 1.5m apart)
    tier_zs = sorted(
        b["lo"][2]
        for b in solid_non_water
        if not b["is_backdrop"] and not b["is_foliage"] and not b["is_expected_float"] and b["footprint"] >= 3.0
    )
    tiers = []
    for z in tier_zs:
        if not tiers or z - tiers[-1][0] >= 1.5:
            tiers.append([z, 1])
        else:
            tiers[-1][1] += 1
    significant_tiers = [round(t[0], 2) for t in tiers if t[1] >= 2]
    if not significant_tiers and tiers:
        significant_tiers = [round(tiers[0][0], 2)]

    # 4. Living detail & foliage ratio
    detail_count = sum(1 for b in boxes if b["is_detail"])
    foliage_count = sum(1 for b in boxes if b["is_foliage"])
    living_detail_ratio = round(detail_count / max(len(boxes), 1), 3)

    # 5. Backdrop continuity (cliffs / mountains forming enclosing silhouette)
    cliffs = [b for b in boxes if b["is_backdrop"] and (b["sz"] >= 3.0 or b["footprint"] >= 8.0)]
    backdrop_status = "none"
    backdrop_max_gap = 0.0
    if len(cliffs) == 1:
        backdrop_status = "single_peak"
    elif len(cliffs) >= 2:
        nearest_gaps = []
        for i, c1 in enumerate(cliffs):
            best = 1e9
            for j, c2 in enumerate(cliffs):
                if i == j:
                    continue
                gx = max(0.0, max(c1["lo"][0], c2["lo"][0]) - min(c1["hi"][0], c2["hi"][0]))
                gy = max(0.0, max(c1["lo"][1], c2["lo"][1]) - min(c1["hi"][1], c2["hi"][1]))
                gap = (gx * gx + gy * gy) ** 0.5
                if gap < best:
                    best = gap
            nearest_gaps.append(best)
        backdrop_max_gap = round(max(nearest_gaps), 2)
        backdrop_status = "fragmented" if backdrop_max_gap > 5.0 else "continuous"

    # Assemble macro composition warnings
    warnings = []
    if eff_scale == "town":
        ortho_clones = [c for c in clone_clusters if c["aligned_orthogonal_pct"] >= 85.0]
        if ortho_clones:
            warnings.append({
                "code": "clone_army_grid",
                "message": (
                    f"{len(ortho_clones)} building/mass group(s) repeat >=4 times with >=85% orthogonal alignment "
                    f"(largest: {ortho_clones[0]['count']}x {ortho_clones[0]['size_m']}m). Build 4-6 distinct archetypes with varied heights/yaw/wings."
                ),
            })
        if "landmark" in composition_goals and len(arch_tops) >= 4 and skyline_ratio is not None and skyline_ratio < 1.8:
            warnings.append({
                "code": "flat_skyline",
                "message": (
                    f"Architectural skyline_ratio is {skyline_ratio} (< 1.8): max height {arch_max_h}m vs median {arch_med_h}m. "
                    "Add a taller hero landmark (temple, pagoda, gate, tower) rising >= 1.8x above typical roofs."
                ),
            })
        if "terraces" in composition_goals and len(significant_tiers) < 2:
            warnings.append({
                "code": "single_flat_tier",
                "message": (
                    f"Only {len(significant_tiers)} ground elevation tier detected ({significant_tiers}). "
                    "Stepped towns/harbors need >= 2 distinct elevation terraces (>= 1.5m apart) linked by stone stairs or ramps."
                ),
            })
    if eff_scale in ("cottage", "town") and reused_buildings:
        top = reused_buildings[0]
        warnings.append({
            "code": "repeated_building_prefab",
            "message": (
                f"{len(reused_buildings)} building prefab(s) appear >= 3 times (largest: prefab {top['prefab_id']} x{top['count']}; "
                f"building variety {building_variety}). Swap in other building prefabs from search_prefabs.py, or kitbash "
                "distinct variants (annex, wing, porch, roof or facade changes) so no two neighbors read as copies."
            ),
        })
    if eff_scale in ("cottage", "town", "interior") and len(boxes) >= 15 and living_detail_ratio < 0.15:
        warnings.append({
            "code": "sparse_living_detail",
            "message": (
                f"living_detail_ratio is {living_detail_ratio} ({detail_count}/{len(boxes)} props/foliage, < 0.15). "
                "Add lanterns, stalls, boats, trees, awnings, furniture, or focal clutter."
            ),
        })
    if "ridge" in composition_goals and backdrop_status == "fragmented":
        warnings.append({
            "code": "disjointed_backdrop",
            "message": (
                f"{len(cliffs)} backdrop cliffs/rocks have isolated gaps up to {backdrop_max_gap}m (> 5.0m). "
                "Overlap jagged crags + foothills + ridge peaks into an enclosing C-shape backdrop."
            ),
        })
    prim_cnt = sum(1 for b in boxes if b["pid"] is not None and 10009001 <= int(b["pid"]) <= 10009009)
    prim_ratio = round(prim_cnt / max(len(boxes), 1), 3) if any(b["pid"] is not None for b in boxes) else None
    if (not allow_primitives) and eff_scale in ("cottage", "town", "interior") and len(boxes) >= 30 and prim_ratio is not None and prim_ratio > 0.60:
        warnings.append({
            "code": "excessive_primitives",
            "message": (
                f"primitive_ratio is {prim_ratio:.0%} ({prim_cnt}/{len(boxes)}, > 60%) on a {eff_scale}-scale scene. "
                "Replace stacked boxes/cylinders with verified official architectural, rock, and foliage prefabs."
            ),
        })

    return {
        "scene_scale": eff_scale,
        "scene_span_m": round(scene_span, 2),
        "total_entities": len(boxes),
        "primitive_ratio": prim_ratio,
        "skyline_ratio": skyline_ratio,
        "arch_max_height_m": arch_max_h,
        "arch_median_height_m": arch_med_h,
        "terrace_tiers": len(significant_tiers),
        "terrace_tier_zs": significant_tiers,
        "living_detail_count": detail_count,
        "foliage_count": foliage_count,
        "living_detail_ratio": living_detail_ratio,
        "backdrop_cliffs": len(cliffs),
        "backdrop_continuity": backdrop_status,
        "backdrop_max_gap_m": backdrop_max_gap,
        "clone_army_count": len(clone_clusters),
        "building_prefab_instances": building_instances,
        "building_prefab_distinct": len(building_reuse),
        "building_prefab_variety": building_variety,
        "repeated_building_prefabs": reused_buildings[:max_findings],
        "warning_count": len(warnings),
        "warnings": warnings,
        "clone_army_clusters": clone_clusters[:max_findings],
    }


def main():
    args = parse_args()
    blend_p = Path(args.blend)
    if not blend_p.is_file():
        print(f"ERROR: --blend file not found: {blend_p}", file=sys.stderr)
        sys.exit(2)
    if args.request and not Path(args.request).is_file():
        print(f"ERROR: --request file not found: {args.request}", file=sys.stderr)
        sys.exit(2)

    requested = {c.strip().lower() for c in args.checks.split(",") if c.strip()}
    unknown = requested - VALID_CHECKS
    if not requested or unknown:
        print(f"ERROR: invalid --checks {sorted(unknown)}; valid choices: {sorted(VALID_CHECKS)}", file=sys.stderr)
        sys.exit(2)

    bpy.ops.wm.open_mainfile(filepath=str(blend_p.resolve()))
    scene = bpy.context.scene
    scene.frame_set(1)
    text_name = scene.get("miliastra_ugc_scene_text_name")
    is_plugin_free = (
        isinstance(text_name, str)
        and text_name in bpy.data.texts
        and any(obj.get("gil_roundtrip_role") == "entity_root" and "miliastra_geometry_kind" in obj
                for obj in scene.objects)
    )
    if args.no_plugin or is_plugin_free:
        ugc_mod, ugc_err = (None, "disabled via --no-plugin" if args.no_plugin else "plugin-free scene")
    else:
        ugc_mod, ugc_err = try_load_miliastra(args.host_dir, args.library)

    report = {"blend": str(blend_p.resolve()), "checks": {}}

    if "integrity" in requested:
        report["checks"]["integrity"] = check_integrity(scene, args, ugc_mod, ugc_err)

    if requested & {"grounding", "coplanar", "clipping", "composition"}:
        ent_verts, ent_faces, ent_names = extract_evaluated_meshes(scene)
        meta = request_meta(args) if (requested & {"grounding", "composition"}) else {}
        rules = load_expected_float(args) if (requested & {"grounding", "composition"}) else None
        if "grounding" in requested:
            report["checks"]["grounding"] = check_grounding(
                ent_verts, ent_faces, ent_names, args.gap_threshold, args.max_findings,
                meta=meta, rules=rules,
                ground_z=None if args.no_world_ground else args.ground_z,
            )
        if "coplanar" in requested:
            report["checks"]["coplanar"] = check_coplanar(ent_verts, ent_faces, ent_names, args.max_findings)
        if "clipping" in requested:
            report["checks"]["clipping"] = check_clipping(ent_verts, ent_faces, ent_names, args.max_findings)
        if "composition" in requested:
            report["checks"]["composition"] = check_composition(
                ent_verts, ent_names, meta=meta, yaws=request_yaws(args),
                rules=rules, scene_scale=args.scene_scale, max_findings=args.max_findings,
                allow_primitives=args.allow_primitives, composition_goals=args.composition_goal,
            )

    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"AUDIT_REPORT_WRITTEN={args.out}")

    summary = {
        k: {sk: sv for sk, sv in v.items() if not sk.endswith("_candidates") and not sk.endswith("_clusters")}
        for k, v in report["checks"].items()
    }
    print("AUDIT_SUMMARY=" + json.dumps(summary, ensure_ascii=False))
    if not args.out:
        for check_name, data in report["checks"].items():
            for key, val in data.items():
                if key.endswith("_candidates") and val:
                    print(f"TOP_{check_name.upper()}_{key.upper()} (showing {min(5, len(val))}/{len(val)}):")
                    for row in val[:5]:
                        print(" ", json.dumps(row, ensure_ascii=False))
    g = report["checks"].get("grounding")
    if args.fail_on_unexpected and g and g.get("unexpected_full_float_count", 0) > 0:
        sys.exit(3)


if __name__ == "__main__":
    main()
