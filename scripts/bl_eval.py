#!/usr/bin/env python3
"""Shared helper (import inside Blender): evaluated world-space vertices per Miliastra entity."""
from __future__ import annotations

import bpy
from mathutils import Vector


def _owner_key(obj):
    cur = obj
    while cur is not None:
        if "gil_entity_id" in cur:
            return str(cur["gil_entity_id"])
        cur = cur.parent
    return None


def visible_mesh_instances():
    """Yield evaluated meshes and their instancers for render and geometry QA."""
    deps = bpy.context.evaluated_depsgraph_get()
    for inst in deps.object_instances:
        obj = inst.object
        if obj.type != "MESH" or obj.hide_viewport or obj.hide_render:
            continue
        owner = inst.parent if (inst.is_instance and inst.parent) else obj
        if not (owner.hide_viewport or owner.hide_render):
            yield inst, owner


def entity_vertices() -> dict[str, list[Vector]]:
    """Return {gil_entity_id: [world-space Vector, ...]} from the evaluated depsgraph (instances included)."""
    out: dict[str, list[Vector]] = {}
    for inst, owner in visible_mesh_instances():
        obj = inst.object
        key = _owner_key(owner)
        if key is None:
            continue
        try:
            mesh = obj.to_mesh()
        except Exception:
            continue
        if mesh is not None:
            mw = inst.matrix_world
            out.setdefault(key, []).extend(mw @ v.co for v in mesh.vertices)
        obj.to_mesh_clear()
    return out


def bounds_of(verts) -> tuple[list[float], list[float]]:
    return (
        [min(v[i] for v in verts) for i in range(3)],
        [max(v[i] for v in verts) for i in range(3)],
    )
