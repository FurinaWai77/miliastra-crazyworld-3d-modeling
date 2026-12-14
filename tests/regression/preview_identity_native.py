"""Run via Blender -b --python-exit-code 1 -P preview_identity_native.py with the native library."""
from pathlib import Path
import sys
import tempfile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from audit_scene import check_integrity, parse_args
from scene_builder import MiliastraSceneBuilder, build_and_save


def run(root):
    b = MiliastraSceneBuilder()
    b.prefab("town", 20001041, "bed", 0, 0, 0)
    b.prefab("town", 20001198, "tree", 0, 0, 2.506)
    b.prefab("town", 20001198, "tinted", 5, 0, 2.506, color=(.3, .2, .1, 1))
    b.box("town", "box", 0, 1, 1, 2, 2, 3, (1, .5, 0, 1))
    blend, req = str(root / "scene.blend"), str(root / "scene.request")
    build_and_save(b, blend_path=blend, request_path=req)
    bpy.ops.wm.open_mainfile(filepath=blend)
    args = parse_args(["--blend", blend, "--request", req])

    def check(expected):
        bpy.context.view_layer.update()
        result = check_integrity(bpy.context.scene, args, None, None)["roundtrip"]
        assert result["status"] == expected, result
        return result["preview"]

    check("verified")
    tree, bed, box = (bpy.data.objects[n] for n in ("tree", "bed", "box"))
    tree.hide_render = True
    assert check("mismatch")["issues"][0]["issue"] == "hidden"
    tree.hide_render = False
    original = tree.instance_collection
    tree.instance_collection = bed.instance_collection
    check("mismatch")
    tree.instance_collection = original
    shader = box.active_material.node_tree.nodes.get("Principled BSDF")
    socket = shader.inputs["Base Color"]
    color = tuple(socket.default_value)
    socket.default_value = (0, 1, 0, 1)
    check("mismatch")
    socket.default_value = color
    box.data.vertices[0].co.x += 2
    check("mismatch")
    box.data.vertices[0].co.x -= 2
    check("verified")
    box["miliastra_geometry_kind"] = "bbox_proxy"
    assert check("unverified")["proxy_count"] == 1
    box["miliastra_geometry_kind"] = "primitive"
    del tree["miliastra_preview_digest_v1"]
    assert check("unverified")["legacy_count"] == 1
    tree.instance_collection = bed.instance_collection
    check("mismatch")
    print("PREVIEW_IDENTITY_OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
