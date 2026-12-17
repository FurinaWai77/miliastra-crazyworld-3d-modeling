"""Run via blender -b --factory-startup --python-exit-code 1 -P tests/blender/editor_gil.py."""
import json
import sys
import tempfile
from pathlib import Path

import bpy
from bpy.props import BoolProperty

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests/regression"))
from test_edit_gil import BENCH, sample_gil, values, pose
import blender_editor_gil as gil
from export_gia import export_request_to_gia


class MG_PT_test(bpy.types.Panel):
    bl_label = "Test"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Miliastra"

    def draw(self, context):
        pass


def document(context, selected, name):
    assert selected
    return {'name': name, 'entities': [{'prefab_id': 20002184, 'name': 'Bamboo'}]}


def action(command, **kwargs):
    assert bpy.ops.miliastra.gil_action(action=command, **kwargs) == {'FINISHED'}


def save(path):
    assert bpy.ops.miliastra.gil_save(filepath=str(path)) == {'FINISHED'}


def blocked(path):
    try:
        gil.edit(bpy.context, path)
    except (ValueError, FileExistsError):
        return
    raise AssertionError('Unsafe write permitted')


bpy.utils.register_class(MG_PT_test)
bpy.types.Scene.mg_selected = BoolProperty(default=True)
gil.register(document, "MG_PT_test")
s = bpy.context.window_manager.mg_gil
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    source = root / 'base.gil'
    source.write_bytes(sample_gil())
    s.source = str(source)
    action('INSPECT')
    assert gil.inspection['before']['scene'] == 0
    s.mode = 'gil-prefab'
    s.geometry = str(BENCH)
    action('PREVIEW')
    assert gil.preview['parts'] == 3
    blocked(source)
    save(root / 'prefab.gil')
    blocked(root / 'prefab.gil')
    gia = root / 'bamboo.gia'
    export_request_to_gia(document(bpy.context, True, "Bamboo"), gia, backend="prefab")
    s.geometry = str(gia)
    action('PREVIEW')
    assert gil.preview['parts'] == 1
    save(root / 'imported.gil')
    s.mode = 'gil-place'
    s.geometry = ""
    s.pose = (2, 1, 3, 90)
    action('ADD')
    s.extra[0].values = (9, 1, 3, 45)
    action('PREVIEW')
    assert gil.preview['after']['scene'] == 2
    prefab_id = gil.preview['prefab_id']
    s.pose[0] = 1
    blocked(root / 'invalid.gil')
    assert not (root / 'invalid.gil').exists()
    s.pose[0] = 2
    placed = root / 'placed.gil'
    save(placed)
    assert [pose(v) for v in values(placed.read_bytes()[20:-4], 5, 1)] == [(2, 1, 3, 90), (9, 1, 3, 45)]
    s.source = str(placed)
    s.mode = 'gil-reuse'
    s.reuse_id = str(prefab_id)
    action('INSPECT')
    action('PREVIEW')
    assert gil.preview['after']['scene_decorations'] == 4
    save(root / 'reused.gil')
    s.source = str(source)
    action('INSPECT')
    action('REMOVE', index=0)
    s.mode = 'gil-scene'
    action('PREVIEW')
    scene = root / 'scene.gil'
    save(scene)
    s.source = str(scene)
    s.find = 'Bam'
    s.mode = 'gil-move'
    action('INSPECT')
    assert gil.inspection['match_count'] == 1
    action('PICK', index=0)
    s.pose = (1, 2, 3, 4)
    action('PREVIEW')
    moved = root / 'moved.gil'
    save(moved)
    assert pose(values(moved.read_bytes()[20:-4], 5, 1)[0]) == (1, 2, 3, 4)
    scene.write_bytes(scene.read_bytes().replace(b'keep me', b'changed'))
    blocked(root / 'stale.gil')
    assert not (root / 'stale.gil').exists()
    s.source = str(moved)
    s.mode = 'gil-delete'
    action('INSPECT')
    blocked(root / 'empty.gil')
    s.delete_name = 'Bamboo'
    s.delete_prefab = '20002184'
    action('PREVIEW')
    assert gil.preview['after']['scene'] == 0
    assert gil.preview['removed'][0]['decoration_ids'] == []
    save(root / 'cleared.gil')

    s.source = str(placed)
    s.find = ''
    s.delete_name = ''
    s.delete_prefab = str(prefab_id)
    action('INSPECT')
    assert gil.inspection['match_count'] == 2
    action('PICK', index=0)
    action('PICK', index=1)
    action('PREVIEW')
    assert len(gil.preview['removed']) == 2
    action('PICK', index=1)
    assert not gil.preview
    s.delete_ids = ''
    s.by_prefix = True
    s.delete_name = s.title[:2]
    s.use_bounds = True
    s.lower = (1, 0, 2)
    s.upper = (4, 2, 4)
    action('PREVIEW')
    assert gil.preview['after']['scene'] == 1
    assert len(gil.preview['removed'][0]['decoration_ids']) == 1
    assert gil.preview['after']['templates'] == gil.preview['before']['templates']
    s.upper[0] = 10
    assert not gil.preview
    blocked(root / 'changed-filters.gil')
    s.upper[0] = 4
    action('PREVIEW')
    trimmed = root / 'trimmed.gil'
    save(trimmed)
    assert [pose(v) for v in values(trimmed.read_bytes()[20:-4], 5, 1)] == [(9, 1, 3, 45)]
    assert len(values(placed.read_bytes()[20:-4], 5, 1)) == 2
    s.mode = 'gil-batch'
    s.source = str(moved)
    original = moved.read_bytes()
    action('INSPECT')
    batch = root / 'plan.json'
    s.plan = str(batch)
    step = dict(tool='native', mode='gil-delete', entity_id=[int(s.entity)])
    batch.write_text(json.dumps(dict(steps=[step])), encoding='utf-8')
    action('PREVIEW')
    assert len(gil.preview['operations']) == 1
    action('DETAILS')
    details = json.loads(bpy.data.texts['GIL-preview.json'].as_string())
    assert details['results'] and details['output_sha256'] == gil.preview['output_sha256']
    blocked(moved)
    step.update(mode='gil-move', at=[[2, 0, 3, 45]])
    batch.write_text(json.dumps(dict(steps=[step])), encoding='utf-8')
    combined = root / 'combined.gil'
    blocked(combined)
    assert not combined.exists()
    action('PREVIEW')
    save(combined)
    blocked(combined)
    assert pose(values(combined.read_bytes()[20:-4], 5, 1)[0]) == (2, 0, 3, 45)
    assert moved.read_bytes() == original
    assert source.read_bytes() == sample_gil()
    print("GIL panel checks passed")
