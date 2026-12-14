"""R9 evaluated geometry: prism and reflected supports, visible instance bounds, material overrides."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from _common import out_dir  # noqa: E402
from audit_scene import check_grounding, extract_evaluated_meshes  # noqa: E402
from bl_eval import entity_vertices  # noqa: E402
from native_appearance import apply_native_appearance  # noqa: E402
from render_preview import _apply_qa_overlay_materials, _is_backdrop_name, build_scene_bvh, compute_focus, compute_scene_bbox  # noqa: E402
from scene_builder import MiliastraSceneBuilder, P_BOX, P_PRISM, build_and_save  # noqa: E402

out = out_dir()
b = MiliastraSceneBuilder("evaluated geometry")
b.add_entity("support", P_PRISM, "prism", 0, 0, 0.5)
b.add_entity("support", P_BOX, "mirrored_box", 3, 0, 0.5, sx=-1)
for x, name in ((0, "standing_prism"), (3, "standing_mirrored"), (5, "floating_control")):
    b.add_entity("prop", P_BOX, name, x, 0, 1.15, 0.2, 0.2, 0.3)
build_and_save(b, blend_path=out / "scene.blend", request_path=out / "scene.request")

scene = bpy.context.scene
verts, faces, names = extract_evaluated_meshes(scene)
report = check_grounding(verts, faces, names, 0.02, 10)
floats = [r["name"] for r in report["full_float_candidates"]]
assert floats == ["floating_control"], report
assert not report["partial_overhang_candidates"], report

original = bpy.data.collections.new("NativePrefab")
parts = bpy.data.collections.new("NativeParts")
sub_assembly = bpy.data.collections.new("NativeSubAssembly")
original.children.link(parts)
original.instance_offset = (2, 0, 0)
sub_assembly.instance_offset = (1, 0, 0)
sub_instance = bpy.data.objects.new("SubAssembly", None)
sub_instance.instance_type = "COLLECTION"
sub_instance.instance_collection = sub_assembly
parts.objects.link(sub_instance)
mesh = bpy.data.objects["standing_prism"].data.copy()
source_material = bpy.data.materials.new("SourceMaterial")
source_material.use_nodes = True
source_node_count = len(source_material.node_tree.nodes)
mesh.materials.append(source_material)
part = bpy.data.objects.new("NativeMeshPart", mesh)
sub_assembly.objects.link(part)

root = bpy.data.objects.new("backdrop_mountain", None)
root["gil_entity_id"] = 50
root["miliastra_geometry_kind"] = "native_asset"
root.instance_type = "COLLECTION"
root.instance_collection = original
root.location = (20, 0, 100)
scene.collection.objects.link(root)
bpy.context.view_layer.update()

before = sorted(tuple(p) for p in entity_vertices()["50"])
backdrops = {o.name for o in scene.objects if _is_backdrop_name(o.name)}
assert root.name in backdrops
(lo, hi), (_, full_hi) = compute_scene_bbox(backdrops)
assert full_hi.z > hi.z + 90
focus = compute_focus("auto", lo, hi, ground_override=0.5, backdrop_names=backdrops)
assert focus["core_h"] == 0.8, focus
bvh, visible_faces, _ = build_scene_bvh()
_, up_normal, support_face, _ = bvh.ray_cast(Vector((3.3, 0, 2)), Vector((0, 0, -1)))
assert visible_faces[support_face] == "mirrored_box" and up_normal.z > 0.99
_, unobscured_faces, _ = build_scene_bvh(hidden_names=backdrops)
assert root.name in visible_faces and root.name not in unobscured_faces

issues = apply_native_appearance(root, {"custom_color_enabled": True, "opacity": 60, "color_argb": 0xFF123456}, {})
assert not issues, issues
bpy.context.view_layer.update()
assert sorted(tuple(p) for p in entity_vertices()["50"]) == before
assert part.material_slots[0].material == source_material
assert len(source_material.node_tree.nodes) == source_node_count

counts = _apply_qa_overlay_materials(scene, {"unexpected_float": {"50"}})
bpy.context.view_layer.update()
assert counts["unexpected_float"] == 1
assert sorted(tuple(p) for p in entity_vertices()["50"]) == before
overlay_materials = {
    slot.material.name
    for instance in bpy.context.evaluated_depsgraph_get().object_instances
    if instance.is_instance and instance.parent.name == root.name
    for slot in instance.object.material_slots
}
assert overlay_materials == {"QAOverlay_Float"}, overlay_materials

root.hide_render = True
bpy.context.view_layer.update()
assert "50" not in entity_vertices()
assert 50 not in extract_evaluated_meshes(scene)[0]
assert (compute_scene_bbox()[0][1] - hi).length < 1e-6
_, hidden_faces, _ = build_scene_bvh()
assert root.name not in hidden_faces

for obj in scene.objects:
    obj.hide_render = True
bpy.ops.mesh.primitive_plane_add(location=(0, 0, 2), rotation=(1.5707963267948966, 0, 0))
bpy.context.object.name = "unsupported_panel"
verts, faces, names = extract_evaluated_meshes(scene)
report = check_grounding(verts, faces, names, 0.02, 10)
assert report["checked_entities"] == report["unexpected_full_float_count"] == 1, report

print("EVALUATED_GEOMETRY=" + json.dumps({"floats": floats, "native_vertices": len(before), "focus": focus}))
