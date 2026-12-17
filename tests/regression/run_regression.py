#!/usr/bin/env python3
"""Offline regression runner for the miliastra-crazyworld-3d-modeling skill.

  python -B tests/regression/run_regression.py [--blender PATH] [--only R1,R2,...] [--out DIR]

Each acceptance row prints PASS/FAIL; a JSON report is written to <out>/report.json. Exit code 1 on any FAIL.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1]
SCRIPTS = SKILL / "scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
from doctor import find_blender  # noqa: E402

RESULTS: list[dict] = []
BLENDER = ""


def rec(rid: str, desc: str, ok: bool, detail="") -> bool:
    RESULTS.append({"id": rid, "desc": desc, "ok": bool(ok), "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {rid} {desc}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)
    return bool(ok)


def run_blender(*args: str, timeout=900) -> tuple[int, str]:
    cmd = [BLENDER, "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
           "--python-expr", "import sys; sys.dont_write_bytecode = True", *args]
    p = subprocess.run(cmd, capture_output=True, timeout=timeout, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return p.returncode, p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")


def run_blender_script(script: Path, *args: str) -> tuple[int, str]:
    return run_blender("--python", str(script), "--", *args)


def tags(text: str, tag: str) -> list[dict]:
    out = []
    for m in re.finditer(rf"^{tag}=(\{{.*\}})\s*$", text, re.M):
        out.append(json.loads(m.group(1)))
    return out


def checks(text: str) -> list[dict]:
    return tags(text, "CHECK")


def tail(text: str, n=600) -> str:
    return text[-n:].replace("\n", " | ")


def build(scene: str, out: Path, bounds_ids: str | None = None) -> str | None:
    if bounds_ids:
        rc, txt = run_blender_script(SCRIPTS / "prefab_bounds.py", "--ids", bounds_ids, "--out", str(out / "bounds.json"), "--refresh")
        pb = tags(txt, "PREFAB_BOUNDS")
        if rc != 0 or not pb:
            rec(f"{scene}.bounds", "prefab_bounds.py runs", False, tail(txt))
            return None
        build.last_pivots = pb[0]["pivots"]
    rc, txt = run_blender_script(HERE / "scenes" / f"{scene}.py", "--out", str(out))
    if rc != 0 or not tags(txt, "SCENE"):
        rec(f"{scene}.build", "scene builds", False, tail(txt, 1500))
        return None
    return txt


def render(out: Path, sub: str, *extra: str) -> dict | None:
    rc, txt = run_blender_script(SCRIPTS / "render_preview.py", "--blend", str(out / "scene.blend"), "--request", str(out / "scene.request"),
                                 "--out-dir", str(out / sub), "--width", "480", "--height", "300", *extra)
    s = tags(txt, "RENDER_PREVIEW_SUMMARY")
    return s[0] if rc == 0 and s else None


def audit(out: Path, *extra: str, blend_name="scene.blend", with_request=True) -> tuple[int, dict | None, str]:
    rpt = out / "audit.json"
    rpt.unlink(missing_ok=True)  # never read a stale report
    request = ("--request", str(out / "scene.request")) if with_request else ()
    rc, txt = run_blender_script(SCRIPTS / "audit_scene.py", "--blend", str(out / blend_name), *request,
                                 "--out", str(rpt), *extra)
    return rc, (json.loads(rpt.read_text(encoding="utf-8")) if rpt.is_file() else None), txt


# ------------------------------------------------------------------------------------------------ scenes
def r1(out: Path):
    out = out / "R1_deep_well"
    if not build("deep_well", out):
        return
    new, old = render(out, "r_auto"), render(out, "r_bbox", "--focus", "bbox")
    if not (new and old):
        return rec("R1", "renders ran", False)
    n, o = new["focus"], old["focus"]
    rec("R1.a", "legacy bbox aiming is collapsed (negative control: focus_z-ground_z >= 12)", o["focus_z"] - o["ground_z"] >= 12, o)
    rec("R1.b", "auto focus stays near the ground band (focus_z-ground_z <= 6, ground_z within 1.5 of 0)",
        n["focus_z"] - n["ground_z"] <= 6 and abs(n["ground_z"]) <= 1.5, n)
    rec("R1.c", "5 QA PNGs written", len(list((out / "r_auto").glob("*.png"))) == 5)


def r2(out: Path):
    out = out / "R2_alpha_chain"
    if not build("alpha_chain", out):
        return
    req = json.loads((out / "scene.request").read_text(encoding="utf-8"))
    collisions = {e["name"]: (e["collision"]["is_active"], e["collision"]["penetrable"]) for e in req["entities"]}
    rec("R2.collision", "add-on export retains explicit collision and climbing flags",
        [collisions[name] for name in ("s55", "s82", "s100")] == [(False, False), (True, False), (True, True)],
        {name: collisions[name] for name in ("s55", "s82", "s100")})
    by = {e["name"]: e["appearance"] for e in req["entities"]}
    rec("R2.a", "request carries opacity 55/82/100", [by["s55"]["opacity"], by["s82"]["opacity"], by["s100"]["opacity"]] == [55.0, 82.0, 100.0], by["s55"])
    rec("R2.b", "color_rgb/color_argb stay independent of opacity (same color for all 3, argb alpha byte untouched)",
        len({(a["color_rgb"], a["color_argb"]) for n, a in by.items() if n.startswith("s")}) == 1)
    fill_appearance = [by[name] for name in ("plain_ice", "tinted_petrified")]
    rec("R2.fill", "add-on export retains untinted ice and tinted petrified fill with fractional opacity",
        [(a["custom_material_enabled"], a["fill_material"], a["custom_color_enabled"]) for a in fill_appearance]
        == [(True, 6710, False), (True, 6711, True)]
        and abs(fill_appearance[1]["opacity"] - 82.3) <= 4e-6, fill_appearance)
    rc, txt = run_blender_script(HERE / "checks.py", "--scene", "alpha", "--blend", str(out / "scene.blend"))
    reopened = checks(txt)
    if rc != 0 or not reopened:
        rec("R2.c", "reopened .blend RNA checks run", False, tail(txt))
    else:
        for c in reopened:
            rec("R2.c." + c["name"], "reopened .blend RNA opacity", c["ok"], c)
    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "export_gia.py"), "--verify", str(out / "scene.gia"), "--compare",
                        str(out / "scene.request"), "--json"], capture_output=True, text=True, encoding="utf-8")
    try:
        v = json.loads(p.stdout)
        rec("R2.d", "gia wire readback matches request (incl. opacity)", p.returncode == 0 and bool(v.get("passed", v.get("verification", {}).get("passed"))), p.stdout[:300])
    except ValueError:
        rec("R2.d", "gia verify emits JSON", False, p.stdout[:300] + p.stderr[:300])
    a, b = render(out, "r_alpha"), render(out, "r_opaque", "--no-alpha")
    rec("R2.e", "render applies 3 semi-transparent materials; --no-alpha applies 0",
        bool(a and b) and a["semi_transparent_applied"] == 3 and b["semi_transparent_applied"] == 0, (a or {}).get("semi_transparent_applied"))
    rc, txt = run_blender_script(HERE / "pixel_diff.py", str(out / "r_alpha" / "01_overview_34.png"), str(out / "r_opaque" / "01_overview_34.png"))
    comparisons = checks(txt)
    if rc != 0 or not comparisons:
        rec("R2.f", "alpha and opaque pixels are compared", False, tail(txt))
    else:
        for c in comparisons:
            rec("R2.f", "alpha render visibly differs from opaque render", c["ok"], c)


def r3(out: Path):
    out = out / "R3_hang_mount"
    if not build("hang_mount", out, "20001172,20001313,20001198,20001015,20001510"):
        return
    pv = build.last_pivots
    rec("R3.a", "prefab_bounds classifies pivots (lantern top, rail center, stone lamp bottom)",
        pv.get("20001172") == "top" and pv.get("20001313") == "center" and pv.get("20001015") == "bottom", pv)
    rc, txt = run_blender_script(HERE / "checks.py", "--scene", "hang", "--blend", str(out / "scene.blend"))
    pivots = checks(txt)
    if rc != 0 or not pivots:
        rec("R3.b", "reopened .blend pivot checks run", False, tail(txt))
    else:
        for c in pivots:
            rec("R3.b." + c["name"], "fit() grounds by measured pivot", c["ok"], c)
    rc, rpt, txt = audit(out, "--checks", "integrity,grounding", "--gap-threshold", "0.1")
    if rc != 0 or not rpt:
        return rec("R3.c", "audit ran", False, tail(txt))
    g = rpt["checks"]["grounding"]
    full = g["full_float_candidates"]
    unexpected = [r["name"] for r in full if not r["expected"]]
    expected = [r["name"] for r in full if r["expected"]]
    rec("R3.c", "exactly one unexpected float: stray_lamp", unexpected == ["stray_lamp"] and g["unexpected_full_float_count"] == 1, g.get("unexpected_full_float_count"))
    rec("R3.d", "designed floats classified as expected (lantern_hang, plaque_wall)", {"lantern_hang", "plaque_wall"} <= set(expected), expected)
    flagged = {r["name"] for r in full + g["partial_overhang_candidates"]}
    rec("R3.e", "grounded parts never listed", not (flagged & {"rail_floor", "pine_ground", "bench_ground", "floor", "wall"}) and
        not any(n.startswith("railrun_") for n in flagged), sorted(flagged))
    rec("R3.f", "cluster summary present and unexpected-first", bool(g["full_float_clusters"]) and g["full_float_clusters"][0]["unexpected"] >= 1)
    rc2, _, _ = audit(out, "--checks", "grounding", "--gap-threshold", "0.1", "--fail-on-unexpected")
    rec("R3.g", "--fail-on-unexpected exits 3", rc2 == 3, rc2)


def r4(out: Path):
    out = out / "R4_ring_layout"
    if not build("ring_layout", out, "20001313,10009008"):
        return
    rc, txt = run_blender_script(HERE / "checks.py", "--scene", "ring", "--blend", str(out / "scene.blend"))
    cs = checks(txt)
    rec("R4.a", "ring checks executed", rc == 0 and len(cs) >= 4, tail(txt))
    for c in cs:
        rec("R4." + c["name"], "yaw formulas / measured heading", c["ok"], c)
    rc, txt = run_blender_script(SCRIPTS / "probe_rotation.py")
    pr = tags(txt, "ROTPROBE")
    rec("R4.probe", "probe_rotation.py self-test exits 0 with 0 failures", rc == 0 and bool(pr) and pr[0]["failed"] == 0, tail(txt))


def r5(out: Path):
    out = out / "R5_stage_flow"

    def stage(name: str) -> tuple[Path, str | None]:
        d_ = out / name
        rc, txt = run_blender_script(HERE / "scenes" / "stage_flow.py", "--out", str(d_), "--stage", name)
        if rc != 0 or not tags(txt, "SCENE"):
            rec(f"R5.{name}.build", f"stage {name} builds", False, tail(txt, 1500))
            return d_, None
        return d_, txt

    bo_dir, txt = stage("blockout")
    if txt:
        gate = [c for c in checks(txt) if c["name"] == "blockout_gate_rejects_final"]
        rec("R5.a", "build_and_save rejects blockout entities in a final build", bool(gate) and gate[0]["ok"])
        rcb, tb = run_blender_script(SCRIPTS / "render_preview.py", "--blend", str(bo_dir / "scene.blend"), "--request", str(bo_dir / "scene.request"),
                                     "--out-dir", str(bo_dir / "blockout_renders"), "--width", "640", "--height", "400")
        previews = list((bo_dir / "blockout_renders").glob("*.png"))
        dimensions = [struct.unpack(">II", data[16:24]) for file in previews
                      if (data := file.read_bytes()).startswith(b"\x89PNG\r\n\x1a\n")]
        rec("R5.c", "blockout renders five 640x400 PNGs despite source render settings",
            rcb == 0 and dimensions == [(640, 400)] * 5, tail(tb))
    fi_dir, txt = stage("final")
    if txt:
        sc = tags(txt, "SCENE")[0]
        rec("R5.b", "final scene has 0 blockout entities and verified gia", "blockout" not in sc["categories"] and sc["gia_verified"], sc)
        verification = tags(txt, "BUILD_SUMMARY")[0]["verification"]
        rec("R5.readback", "building verifies the binary only",
            verification == {"gia_wire_readback": "passed", "geometry_audit": "not_run",
                             "visual_review": "not_run", "in_game": "not_run"}, verification)
    ov_dir, txt = stage("over")
    if txt:
        ov = tags(txt, "SCENE")[0]
        rec("R5.d", "classic over the 200 budget: builder warns and keeps the requested mode",
            ov["export_mode"] == "classic" and any("classic budget" in w for w in ov["warnings"]), ov)
        rc, rpt, t = audit(ov_dir, "--checks", "integrity")
        integ = (rpt or {}).get("checks", {}).get("integrity", {})
        rt = integ.get("roundtrip", {})
        rec("R5.e", "audit auto-detects mode from request (verified, source=request)",
            rc == 0 and rt.get("status") == "verified" and rt.get("exact_equal") is True
            and rt.get("export_mode") == "classic" and rt.get("export_mode_source") == "request", rt or tail(t))
        rec("R5.e2", "audit reports primitive_ratio and warns when >60%", integ.get("primitive_ratio") == 1.0 and bool(integ.get("primitive_note")), integ.get("primitive_ratio"))
        rc, rpt, t = audit(ov_dir, "--checks", "integrity", "--export-mode", "unlimited")
        rt2 = (rpt or {}).get("checks", {}).get("integrity", {}).get("roundtrip", {})
        rec("R5.f", "explicit unlimited mode on a classic request reports a mismatch",
            rc == 0 and rt2.get("status") == "mismatch" and rt2.get("exact_equal") is False
            and rt2.get("export_mode") == "unlimited" and rt2.get("export_mode_source") == "cli", rt2 or tail(t))
    # one-build-per-process guard
    code = "\n".join([
        f"import sys",
        f"sys.path.insert(0, r'{SCRIPTS}')",
        "import scene_builder as sb",
        "sb._BUILDS = 1",
        "b = sb.MiliastraSceneBuilder('g')",
        "b.box('a', 'b', 0, 1, 0, 1, 0, 1, [1, 1, 1, 1])",
        "try:",
        "    sb.build_and_save(b, blend_path='x.blend', request_path='x.request')",
        "    print('GUARD=FAIL')",
        "except RuntimeError as e:",
        "    print('GUARD=OK' if 'ONE build per Blender process' in str(e) else f'GUARD=FAIL:{e}')",
    ])
    rc, txt = run_blender("--python-expr", code)
    rec("R5.g", "second build in the same process raises a clear error (guard unit)", rc == 0 and "GUARD=OK" in txt, tail(txt))

def r6(out: Path):
    out = out / "R6_audit_gates"
    wf_dir = out / "waterfalls_only"
    rc, txt = run_blender_script(HERE / "scenes" / "audit_gates.py", "--out", str(wf_dir), "--variant", "waterfalls_only")
    if rc != 0 or not tags(txt, "SCENE"):
        return rec("R6.wf.build", "waterfalls_only builds", False, tail(txt, 1000))
    rc, rpt, txt = audit(wf_dir, "--checks", "integrity,composition")
    comp = (rpt or {}).get("checks", {}).get("composition", {})
    codes = {w["code"] for w in comp.get("warnings", [])}
    rec("R6.a", "waterfalls + aqueduct piers do NOT trigger clone_army_grid (negative control)",
        rc == 0 and "clone_army_grid" not in codes and comp.get("clone_army_count", 99) == 0, comp.get("warnings"))

    baseline = (rpt or {}).get("checks", {}).get("integrity", {}).get("roundtrip", {})
    rec("R6.transforms.baseline", "audit detects an unchanged plugin-free scene and verifies the request",
        rc == 0 and baseline.get("exact_equal") is True and baseline.get("status") == "verified"
        and baseline.get("source") == "embedded_snapshot_plugin_free", baseline)
    edited = wf_dir / "moved.blend"
    move_code = "\n".join([
        "import bpy",
        "roots = [o for o in bpy.context.scene.objects if o.get('gil_roundtrip_role') == 'entity_root']",
        "roots[0].location.x += 35",
        "roots[1].rotation_euler.z += 0.4",
        "roots[2].scale.y *= 2",
        f"bpy.ops.wm.save_as_mainfile(filepath={str(edited.resolve())!r})",
    ])
    rc, txt = run_blender(str(wf_dir / "scene.blend"), "--python-expr", move_code)
    if rc != 0:
        return rec("R6.transforms.edited", "scene accepts manual Blender edits", False, tail(txt))
    rc, moved, _ = audit(wf_dir, "--no-plugin", "--checks", "integrity", blend_name=edited.name)
    live = (moved or {}).get("checks", {}).get("integrity", {}).get("roundtrip", {})
    rec("R6.transforms.edited", "manual translation, rotation and scale edits mismatch an unchanged snapshot",
        rc == 0 and live.get("status") == "mismatch" and live.get("exact_equal") is False
        and live.get("snapshot_equal") is True and live.get("changed_entity_count") == 3
        and abs(live.get("max_pos_err", 0) - 35) < 0.001, live)

    bad_dir = out / "bad_scene"
    rc, txt = run_blender_script(HERE / "scenes" / "audit_gates.py", "--out", str(bad_dir), "--variant", "bad_scene")
    if rc != 0 or not tags(txt, "SCENE"):
        return rec("R6.bad.build", "bad_scene builds", False, tail(txt, 1000))
    rc, rpt, txt = audit(bad_dir, "--no-plugin", "--budget", "1000", "--checks", "integrity,grounding,composition")
    if rc != 0 or not rpt:
        return rec("R6.bad.audit", "bad_scene audit runs", False, tail(txt))
    checks_d = (rpt or {}).get("checks", {})
    icodes = {w["code"] for w in checks_d.get("integrity", {}).get("warnings", [])}
    gcodes = {w["code"] for w in checks_d.get("grounding", {}).get("warnings", [])}
    ccodes = {w["code"] for w in checks_d.get("composition", {}).get("warnings", [])}
    rec("R6.b", "identical orthogonal shop boxes STILL trigger clone_army_grid (positive control)",
        "clone_army_grid" in ccodes, sorted(ccodes))
    rec("R6.c.town", "town scale reports unsupported structures at 24% exempted",
        gcodes == {"structural_expected_float"}, sorted(gcodes))
    rc, cottage, _ = audit(bad_dir, "--no-plugin", "--scene-scale", "cottage", "--checks", "grounding")
    cottage_warnings = {w["code"] for w in (cottage or {}).get("checks", {}).get("grounding", {}).get("warnings", [])}
    rec("R6.c.cottage", "the same exemptions trigger the lower cottage threshold",
        rc == 0 and cottage_warnings == {"excessive_expected_float", "structural_expected_float"}, sorted(cottage_warnings))
    integrity = checks_d.get("integrity", {})
    rec("R6.d", "a generous cap allows a low item count; primitive audit remains active",
        icodes == {"excessive_primitives"} and "excessive_primitives" in ccodes
        and integrity.get("within_budget") is True and integrity.get("budget_utilization", 1) < 0.5,
        [sorted(icodes), sorted(ccodes)])
    rec("R6.landscape.default", "a flat village requires no terraces, tall landmark or ridge",
        not ({"flat_skyline", "single_flat_tier", "disjointed_backdrop"} & ccodes), sorted(ccodes))
    rc2, rpt2, _ = audit(bad_dir, "--no-plugin", "--budget", "5", "--composition-goal", "landmark",
                         "--composition-goal", "terraces", "--allow-primitives", "--checks", "integrity,composition")
    icodes2 = {w["code"] for w in (rpt2 or {}).get("checks", {}).get("integrity", {}).get("warnings", [])}
    ccodes2 = {w["code"] for w in (rpt2 or {}).get("checks", {}).get("composition", {}).get("warnings", [])}
    rec("R6.cap", "exceeding the cap raises a budget warning", "budget_exceeded" in icodes2, sorted(icodes2))
    rec("R6.landscape.requested", "explicit skyline and terrace goals identify a low, flat village",
        {"flat_skyline", "single_flat_tier"} <= ccodes2, sorted(ccodes2))
    rec("R6.e", "--allow-primitives suppresses excessive_primitives (negative control)",
        rc2 == 0 and "excessive_primitives" not in icodes2 and "excessive_primitives" not in ccodes2, [sorted(icodes2), sorted(ccodes2)])
    rec("R6.f", "primitive shop boxes do NOT trigger repeated_building_prefab (negative control)",
        "repeated_building_prefab" not in ccodes, sorted(ccodes))

    rep_dir = out / "repeated_buildings"
    rc, txt = run_blender_script(HERE / "scenes" / "audit_gates.py", "--out", str(rep_dir), "--variant", "repeated_buildings")
    if rc != 0 or not tags(txt, "SCENE"):
        return rec("R6.rep.build", "repeated_buildings builds", False, tail(txt, 1000))
    rc, rpt, txt = audit(rep_dir, "--no-plugin", "--scene-scale", "town", "--checks", "composition")
    comp = (rpt or {}).get("checks", {}).get("composition", {})
    codes = {w["code"] for w in comp.get("warnings", [])}
    reused = {c["prefab_id"]: c["count"] for c in comp.get("repeated_building_prefabs", [])}
    rec("R6.g", "a yaw-jittered building prefab reused 4x triggers repeated_building_prefab (positive control)",
        rc == 0 and "repeated_building_prefab" in codes and reused == {20009101: 4}
        and comp.get("building_prefab_distinct") == 3, [sorted(codes), reused, comp.get("building_prefab_variety")])


def r7(out: Path):
    out = out / "R7_blender_meshes"
    out.mkdir(exist_ok=True)
    entity_id = 1098900001
    blend = out / "scene.blend"
    setup = "\n".join([
        "import bpy",
        "bpy.data.objects['Cube'].location.z = 3",
        "bpy.ops.mesh.primitive_cube_add(location=(4, 0, 3))",
        f"bpy.context.object.name = {str(entity_id)!r}",
        "bpy.ops.mesh.primitive_cube_add(location=(8, 0, 3))",
        "bpy.context.object.name = 'Cube_2'",
        f"bpy.context.object['gil_entity_id'] = {str(entity_id)!r}",
        f"bpy.ops.wm.save_as_mainfile(filepath={str(blend.resolve())!r})",
    ])
    rc, txt = run_blender("--python-expr", setup)
    if rc != 0:
        return rec("R7.setup", "Blender saves mixed plain and tagged meshes", False, tail(txt))

    rc, rpt, txt = audit(out, "--no-plugin", "--checks", "grounding", with_request=False)
    grounding = (rpt or {}).get("checks", {}).get("grounding", {})
    candidates = grounding.get("full_float_candidates", [])
    rec("R7.a", "grounding reports all three unsupported meshes without a companion request",
        rc == 0 and grounding.get("unexpected_full_float_count") == 3
        and {(row["name"], row["key"]) for row in candidates}
        == {("Cube", "Cube"), (str(entity_id), str(entity_id)), ("Cube_2", str(entity_id))},
        candidates or tail(txt))

    (out / "scene.request").write_text(json.dumps({"entities": [{"entity_id": entity_id, "prefab_id": 20001172}]}),
                                       encoding="utf-8")
    (out / "scene.request.expected_float.json").write_text(json.dumps({"entity_ids": [entity_id]}), encoding="utf-8")
    rc, rpt, txt = audit(out, "--no-plugin", "--checks", "grounding,coplanar,clipping,composition",
                         "--expected-float", "Cube", "--fail-on-unexpected")
    audited = (rpt or {}).get("checks", {})
    grounding = audited.get("grounding", {})
    matches = {row["name"]: (row["prefab_id"], row["rule"]) for row in grounding.get("full_float_candidates", [])}
    cube_cluster = next((row for row in grounding.get("full_float_clusters", []) if row["cluster"] == "Cube"), {})
    rec("R7.b", "only the tagged mesh inherits request metadata and its entity-ID exemption",
        rc == 3 and matches == {"Cube": (None, "name_prefix:Cube"), str(entity_id): (None, None),
                                "Cube_2": (20001172, "entity_id")}, matches or tail(txt))
    rec("R7.c", "mixed mesh identities stay distinct in geometry checks and retain name clustering",
        set(audited) == {"grounding", "coplanar", "clipping", "composition"}
        and audited["composition"]["total_entities"] == 3
        and cube_cluster.get("count") == cube_cluster.get("expected") == 2, cube_cluster)


def r8(out: Path):
    from audit_scene import load_expected_float
    from render_preview import load_custom_vistas

    out = (out / "R8_request_sidecars").resolve()
    out.mkdir(parents=True, exist_ok=True)
    request = out / "scene.request"
    authored_cameras = out / "authored_cameras.json"
    authored_cameras.write_text(
        json.dumps([{"name": "authored", "location": [4, -4, 2], "target": [0, 0, 1]}]), encoding="utf-8"
    )
    build_code = """
import sys
sys.path.insert(0, {scripts!r})
from scene_builder import MiliastraSceneBuilder, P_BOX, build_and_save
b = MiliastraSceneBuilder("sidecars")
b.add_entity("prop", P_BOX, {name!r}, 0, 0, 3, 1, 1, 1, float_ok={annotated!r})
if {annotated!r}:
    b.add_vista("obsolete", (3, -4, 2), (0, 0, 1))
build_and_save(b, blend_path={blend!r}, request_path={request!r})
"""
    args = SimpleNamespace(request=str(request), expected_float="", cameras=None)
    prior_id = None
    for annotated, name in ((True, "hanging"), (False, "unsupported")):
        rc, txt = run_blender("--python-expr", build_code.format(
            scripts=str(SCRIPTS), blend=str(out / "scene.blend"), request=str(request),
            annotated=annotated, name=name,
        ))
        summaries = tags(txt, "BUILD_SUMMARY")
        if rc != 0 or not summaries:
            return rec("R8.build", f"{name} scene builds", False, tail(txt, 1000))

        entity = json.loads(request.read_bytes())["entities"][0]
        vista_names = [v["name"] for v in load_custom_vistas(args)]
        exemptions = load_expected_float(args)["entity_ids"]
        if annotated:
            prior_id = entity["entity_id"]
            rec("R8.a", "a build publishes its registered camera and floating-entity exemption",
                vista_names == ["obsolete"] and exemptions == {prior_id} and summaries[0]["vista_count"] == 1,
                (vista_names, sorted(exemptions)))
        else:
            rec("R8.b", "rebuilding the same request clears old automatic cameras and exemptions",
                entity["name"] == name and entity["entity_id"] == prior_id and not vista_names and not exemptions
                and summaries[0]["vista_count"] == 0 and summaries[0]["vistas_path"] is None,
                (entity["name"], vista_names, sorted(exemptions)))

    args.cameras = str(authored_cameras)
    explicit_vistas = [v["name"] for v in load_custom_vistas(args)]
    rec("R8.c", "explicit authored cameras remain available after rebuilding",
        explicit_vistas == ["authored"], explicit_vistas)


def r9(out: Path):
    folder = out / "R9_evaluated_geometry"
    rc, txt = run_blender_script(HERE / "scenes" / "evaluated_geometry.py", "--out", str(folder))
    rec("R9", "evaluated support, native appearance and QA overlays preserve visible instance geometry",
        rc == 0 and bool(tags(txt, "EVALUATED_GEOMETRY")), tail(txt, 1200))


def d(out: Path):
    txt = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    ref_paths = sorted((SKILL / "references").glob("*.md"))
    refs = "".join(p.read_text(encoding="utf-8") for p in ref_paths)
    for key, where in (("references/hero-props.md", txt), ("heading_to_yaw", refs), ("prefab_bounds.py", txt), ("probe_rotation.py", refs + txt),
                       ("--expected-float", refs + txt), ("blockout", txt), ("opacity=", refs + txt), ("anchor=\"top\"", refs + txt),
                       ("primitive_ratio", refs), ("Six-Point Visual QA Checklist", refs),
                       ("vista_ref_match", txt + refs), ("excessive_expected_float", txt + refs)):
        rec(f"D.{key}", f"docs mention {key}", key in where)
    docs = (SKILL / "SKILL.md", SKILL / "README.md", *ref_paths, HERE / "README.md",
            SCRIPTS / "offline_gia" / "使用说明.md")
    missing = []
    for path in docs:
        source = path.read_text(encoding="utf-8")
        for markdown, html in re.findall(r'\]\(([^)\s]+)\)|(?:href|src)="([^"]+)"', source):
            target = markdown or html
            uri = urlsplit(target)
            if uri.scheme or uri.netloc:
                continue
            dest = (path.parent / unquote(uri.path)).resolve() if uri.path else path
            if not dest.exists() or (
                uri.fragment and dest.suffix == ".md"
                and unquote(uri.fragment) not in markdown_anchors(dest.read_text(encoding="utf-8"))
            ):
                missing.append(f"{path.relative_to(SKILL)} -> {target}")
    rec("D.links", "relative documentation links and Markdown anchors resolve", not missing, missing)


def markdown_anchors(text: str) -> set[str]:
    anchors = set(re.findall(r'<a\s+(?:id|name)="([^"]+)"', text))
    headings = re.findall(r"^#{1,6} +(.+?) *#* *$", text, re.M)
    for heading in headings:
        heading = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading).lower()
        base = re.sub(r"[^\w -]", "", heading).replace(" ", "-")
        slug = base
        index = 1
        while slug in anchors:
            slug = f"{base}-{index}"
            index += 1
        anchors.add(slug)
    return anchors


def main():
    global BLENDER
    scenarios = {"R1": r1, "R2": r2, "R3": r3, "R4": r4, "R5": r5, "R6": r6, "R7": r7, "R8": r8, "R9": r9, "D": d}
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender")
    ap.add_argument("--only", default=",".join(scenarios), help="Comma-separated scenario IDs (R1–R9, D)")
    ap.add_argument("--out", type=Path, help="Artifact directory (default: a new system temporary directory)")
    a = ap.parse_args()
    selected = {name.strip().upper() for name in a.only.split(",")}
    unknown = selected - scenarios.keys()
    if unknown:
        ap.error(f"unknown scenario ID(s): {', '.join(repr(name) for name in sorted(unknown))}")
    if selected - {"D"}:
        BLENDER = find_blender(a.blender)
        if not BLENDER:
            sys.exit("Blender not found (set BLENDER_BIN or --blender)")
    out = a.out.resolve() if a.out is not None else Path(tempfile.mkdtemp(prefix="miliastra-3d-regression-"))
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for k, fn in scenarios.items():
        if k in selected:
            try:
                fn(out)
            except Exception as exc:  # noqa: BLE001
                rec(k, "scenario crashed", False, repr(exc))
    bad = [r for r in RESULTS if not r["ok"]]
    (out / "report.json").write_text(json.dumps({"seconds": round(time.time() - t0, 1), "results": RESULTS}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(RESULTS) - len(bad)}/{len(RESULTS)} passed in {time.time() - t0:.0f}s -> {out / 'report.json'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
