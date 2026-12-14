"""Run inside Blender with the native preview library. No scene files are written."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import audit_scene as audit
from planting import BEDS
from prefab_bounds import load_native_entities


def main():
    bamboo, slab, rock, pot = 20002184, 20001307, 20002171, 20001477
    _, errors = load_native_entities([*BEDS, bamboo, slab, rock, pot, 20001185], None)
    assert not errors, errors
    scene = bpy.context.scene
    catalog = audit.load_catalog_semantics()
    roots = {int(o["gil_entity_id"]): o for o in scene.objects}
    for obj in roots.values():
        obj.hide_render = True
    meta, inverse = {}, {}

    def place(pid, xyz, scale=1.):
        obj = roots[pid].copy()
        obj.hide_render = False
        obj.location = xyz
        obj.scale = (scale,) * 3
        key = len(meta) + 1
        obj["gil_entity_id"] = str(key)
        scene.collection.objects.link(obj)
        meta[key] = (pid, f"item{key}")
        return key, obj

    for i, (pid, (_, z, _)) in enumerate(BEDS.items()):
        key, obj = place(pid, (i*30, 0, -2), 1.25)
        obj.rotation_euler.z = .58
        bpy.context.view_layer.update()
        inverse[key] = obj.matrix_world.inverted()
        place(bamboo, obj.matrix_world @ Vector((0, 0, z)), .35)
    # Paving covers an otherwise valid patch. The root is buried 0.52 m.
    key, obj = place(20001041, (0, 30, -2.506))
    bpy.context.view_layer.update()
    inverse[key] = obj.matrix_world.inverted()
    place(slab, (0, 30, 0))
    paved, _ = place(bamboo, (0, 30, -.32))
    place(pot, (1, 30, .20))
    key, obj = place(20002822, (30, 30, 0))
    bpy.context.view_layer.update()
    inverse[key] = obj.matrix_world.inverted()
    edge, _ = place(bamboo, (31.51, 30, .40), .25)
    place(rock, (60, 30, 0))
    bpy.context.view_layer.update()
    v, f, names = audit.extract_evaluated_meshes(scene)
    points = v[len(meta)]
    peak = max(points, key=lambda p: p.z)
    stone, _ = place(bamboo, peak)
    air, _ = place(bamboo, (90, 30, 2))
    # The five original probes land in grass while a raised petal crosses the rim.
    bed, obj = place(20002822, (0, 60, 0))
    meta[bed] = (20002822, "路面旁的绿地")
    flower, plant = place(20001185, (0, 60, 0))
    bpy.context.view_layer.update()
    inverse[bed] = obj.matrix_world.inverted()
    points = audit.extract_evaluated_meshes(scene)[0][flower]
    plant.location.z = .348 - min(p.z for p in points) - .08
    place(bamboo, (0, 60, .348), .35)
    bpy.context.view_layer.update()
    v, f, names = audit.extract_evaluated_meshes(scene)

    def run(limit):
        return audit.check_grounding(v, f, names, .25, limit, meta=meta, catalog_text=catalog,
                                     bed_inverse=inverse)

    result = run(100)
    assert result["planting_count"] == len(BEDS) + 6, result["planting_count"]
    issues = {(r["key"], r["issue"], r["support_prefab_id"]) for r in result["planting_candidates"]}
    assert (paved, "paving", slab) in issues, issues
    assert (edge, "outside_patch", 20002822) in issues, issues
    assert (stone, "rock", rock) in issues, issues
    assert (air, "no_surface", None) in issues, issues
    assert (flower, "rim_intersection", 20002822) in issues, issues
    assert not any(issue == "paving" and pid == 20002822 for _, issue, pid in issues)
    assert result["planting_review_count"] == 5, issues
    assert len(result["planting_pairs"]) == len(BEDS)
    limited = run(1)
    assert limited["candidates_truncated"] and len(limited["planting_candidates"]) == 1
    print("PLANTING_OK", len(BEDS), "native beds, paving, rock, rim, missing support, pot exclusion and truncation")


if __name__ == "__main__":
    main()
