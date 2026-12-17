"""Run in background Blender with YUANXING_LIBRARY and MILIASTRA_THUMBS."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests/regression")]
import blender_editor as editor
from test_edit_gil import sample_gil


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    editor.register()
    context = bpy.context
    scene = context.scene
    assert all(not lib.xinggou for lib in editor.sources.values())
    assert all((editor.thumb_root / f'{pid}.png').is_file() for pid in editor.index)
    scene.mg_query = '20002111'
    scene.mg_page = 999
    assert scene.mg_page == 1 and editor.matches(scene.mg_query) == ['20002111']
    assert not editor.matches('20002111', '岩石')
    scene.cursor.location = (5, 6, 7)
    bpy.ops.miliastra.place(pid=20002111, position=(1, 2, 3))
    obj = context.object
    obj.rotation_euler = (.3, .4, .5)
    obj.scale = (1.2, .8, 2)
    scene.mg_color = (1, .25, .5)
    bpy.ops.miliastra.color(action='APPLY')
    bpy.ops.miliastra.place(pid=20001137)
    assert tuple(context.object.location) == (5, 6, 7)
    assert len(editor.document(context, True, 'test')['entities']) == 1
    lamp = editor.document(context, False, 'test')['entities'][0]
    assert lamp['position'] == dict(x=1, y=3, z=2)
    assert lamp['appearance']['color_rgb'] == 0xff4080
    with TemporaryDirectory() as folder:
        root = Path(folder)
        source = root / 'source.gil'
        source.write_bytes(sample_gil())
        settings = context.window_manager.mg_gil
        settings.source = str(source)
        bpy.ops.miliastra.gil_action(action='INSPECT')
        for mode in ['gil-scene', 'gil-prefab', 'gil-place']:
            settings.mode = mode
            bpy.ops.miliastra.gil_action(action='PREVIEW')
            assert editor.gil.preview['parts'] == 2
            destination = root / (mode + '.gil')
            assert bpy.ops.miliastra.gil_save(filepath=str(destination)) == {'FINISHED'}
            assert destination.read_bytes() != source.read_bytes()
        assert source.read_bytes() == sample_gil()
    print('Editor session PASS', len(editor.index))


if __name__ == '__main__':
    run()
