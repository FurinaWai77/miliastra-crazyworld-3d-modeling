"""Run with Blender --factory-startup -b --python-exit-code 1 and YUANXING_LIBRARY set."""
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import blender_editor as editor
import blender_editor_color as color
from export_gia import export_request_to_gia, decode_gia_bytes


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    editor.register()
    bpy.ops.miliastra.place(pid=20002111)
    original = bpy.context.object
    base = original.instance_collection
    bpy.ops.object.duplicate()
    copy = bpy.context.object
    scene = bpy.context.scene
    scene.mg_color = (1, 0, 128/255)
    scene.mg_blend = '6701'
    scene.mg_opacity = 42
    assert bpy.ops.miliastra.color(action='APPLY') == {'FINISHED'}
    assert copy.instance_collection != base and original.instance_collection == base
    assert not color.appearance(original)
    assert color.appearance(copy)['color_rgb'] == 0xff0080
    assert any(slot.material.diffuse_color[1] == 0 for mesh in copy.instance_collection.all_objects
               for slot in mesh.material_slots if slot.material)
    scene.mg_color = (0, 0, 0)
    bpy.ops.miliastra.color(action='PICK')
    assert scene.mg_color[0] == 1
    original.select_set(True)
    bpy.ops.miliastra.color(action='APPLY')
    assert copy.instance_collection == original.instance_collection
    with tempfile.TemporaryDirectory() as directory:
        blend = str(Path(directory) / 'tint.blend')
        bpy.ops.wm.save_as_mainfile(filepath=blend, relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=blend)
        doc = editor.document(bpy.context, False, 'Tint')
        for backend in ('static', 'prefab'):
            path = Path(directory) / (backend + '.gia')
            export_request_to_gia(doc, path, backend=backend)
            data = decode_gia_bytes(path.read_bytes())
            tinted = [e for e in data['entities'] if e['prefab_id'] == 20002111]
            assert len(tinted) == 2
            for ent in tinted:
                app = ent['appearance']
                assert app['color_rgb'] == 0xff0080 and app['color_argb'] == 0xffff0080
                assert app['opacity'] == 42 and app['blend_mode'] == 6701
        assert bpy.ops.miliastra.color(action='CLEAR') == {'FINISHED'}
        assert all(not color.appearance(obj) and not obj.instance_collection.get('mg_color_variant')
                   for obj in editor.parts(bpy.context, False))
        scene = bpy.context.scene
        scene.mg_blend = '6700'
        scene.mg_opacity = 0
        bpy.ops.miliastra.color(action='APPLY')
        assert color.appearance(bpy.context.object)['opacity'] == 0
        bpy.ops.miliastra.place(pid=20002184, replace=True)
        assert not color.appearance(bpy.context.object)
        bpy.ops.miliastra.place(pid=20002111)
        assert not bpy.context.object.instance_collection.get('mg_color_variant')
        if '10007002' in editor.sources:
            bpy.ops.miliastra.place(pid=10007002)
            assert bpy.ops.miliastra.color(action='APPLY') == {'CANCELLED'}
            assert not color.appearance(bpy.context.object)
    print("Editor color PASS")


if __name__ == '__main__':
    run()
