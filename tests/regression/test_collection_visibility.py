"""Exercise render visibility across linked and instanced collection paths."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from doctor import find_blender


SETUP = """
import bpy
from bl_eval import render_visible_viewport, visible_mesh_instances
from export_webgl_preview import visible_instance_children
from render_preview import compute_scene_bbox

bpy.ops.wm.read_factory_settings(use_empty=True)
root = bpy.context.scene.collection

def folder(name, parent=None, disabled=False):
    coll = bpy.data.collections.new(name)
    if parent:
        parent.children.link(coll)
    coll.hide_render = disabled
    return coll

def cube(name, parent, x):
    bpy.ops.mesh.primitive_cube_add(location=(x, 0, 0))
    obj = bpy.context.object
    obj.name = name
    root.objects.unlink(obj)
    parent.objects.link(obj)
    return obj

def instance(name, parent, source, x):
    obj = bpy.data.objects.new(name, None)
    obj.instance_type = "COLLECTION"
    obj.instance_collection = source
    obj.location.x = x
    parent.objects.link(obj)

disabled = folder("Disabled", root, True)
inner = folder("Inner", disabled)
cube("InvisibleWall", inner, 0).location.y = -2
hero = cube("Hero", inner, 0)
root.objects.link(hero)
asset = folder("Asset")
cube("Instanced", asset, 0)
hidden = folder("HiddenChild", asset, True)
cube("InvisibleChild", folder("Grandchild", hidden), 100)
instance("Off", inner, asset, 200)
instance("On", root, asset, 4)
instance("DisabledSource", root, disabled, 300)
bpy.ops.wm.save_as_mainfile(filepath=blend)

visible = [(inst.object.name, owner.name) for inst, owner in visible_mesh_instances()]
assert sorted(visible) == [("Hero", "Hero"), ("Instanced", "On")], visible
lo, hi = compute_scene_bbox()[1]
assert tuple(lo) == (-1, -1, -1) and tuple(hi) == (5, 1, 1)
try:
    with render_visible_viewport(), visible_instance_children():
        raise RuntimeError("interrupted")
except RuntimeError as exc:
    assert str(exc) == "interrupted"
assert hidden.name in asset.children
assert not any(item.hide_viewport for item in (*bpy.data.collections, *bpy.data.objects))
"""


class CollectionVisibilityTests(unittest.TestCase):
    def test_hidden_ancestors_and_alternate_links(self):
        blender = find_blender()
        if not blender:
            self.skipTest("Blender is required for collection visibility")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blend = root / "scene.blend"
            cameras = root / "vistas.json"
            cameras.write_text(json.dumps([dict(name="front", location=[0, -5, 0], target=[0, 0, 0])]))
            cli = [blender, "--factory-startup", "--background", "--disable-autoexec",
                   "--python-exit-code", "1", "--python-expr", "import sys; sys.dont_write_bytecode = True"]
            setup = f"import sys\nsys.path.insert(0, {str(SCRIPTS)!r})\nblend = {str(blend)!r}\n" + SETUP
            subprocess.run([*cli, "--python-expr", setup], check=True, capture_output=True)
            original = blend.read_bytes()
            report = root / "visibility.json"
            subprocess.run([*cli, "--python", str(SCRIPTS / "check_visibility.py"), "--",
                            "--blend", str(blend), "--cameras", str(cameras), "--subject-prefix", "Hero",
                            "--out", str(report)], check=True, capture_output=True)
            view, = json.loads(report.read_bytes())["views"]
            self.assertEqual(view["visible_fraction"], 1)
            self.assertEqual(view["occluders"], {})

            glb = root / "model.glb"
            subprocess.run([*cli, "--python", str(SCRIPTS / "export_webgl_preview.py"), "--",
                            "--blend", str(blend), "--out", str(root / "preview.html"),
                            "--glb-out", str(glb)], check=True, capture_output=True)
            data = glb.read_bytes()
            doc = json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])
            self.assertCountEqual([n["name"] for n in doc["nodes"] if "mesh" in n], ["Hero", "Instanced"])
            self.assertEqual(blend.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
