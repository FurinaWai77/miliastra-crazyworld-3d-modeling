"""Session-local UI for edit_gil. Never open a save until an explicit inspection."""
import json
import math
import struct
import tempfile
from pathlib import Path
from types import SimpleNamespace

import bpy
from bpy.props import (CollectionProperty, EnumProperty, FloatVectorProperty,
                       IntProperty, PointerProperty, StringProperty)
from bpy_extras.io_utils import ExportHelper

import edit_gil


class MG_GilPose(bpy.types.PropertyGroup):
    values: FloatVectorProperty(size=4, precision=4)


class MG_GilSettings(bpy.types.PropertyGroup):
    source: StringProperty(name="源存档", subtype='FILE_PATH')
    find: StringProperty(name="搜索实体")
    page: IntProperty(name="页", default=1, min=1)
    mode: EnumProperty(name="操作", items=[
        ('gil-prefab', "仅新增静态元件", ""),
        ('gil-place', "新增元件并放置", ""),
        ('gil-scene', "追加独立静态物件", ""),
        ('gil-move', "移动已有静态实体", ""),
    ])
    geometry: StringProperty(name="外部文件", subtype='FILE_PATH', description="留空使用面板物件，或指定 GIA、JSON、REQUEST")
    title: StringProperty(name="元件名称", default="静态元件")
    entity: StringProperty(name="场景实体 ID")
    pose: FloatVectorProperty(size=4, precision=4)
    extra: CollectionProperty(type=MG_GilPose)


# Keep reports out of .blend files, and bind previews to the exact input/output bytes.
inspection = {}
preview = {}
get_document = None
ERRORS = (ValueError, OSError, RuntimeError, KeyError, TypeError, OverflowError, struct.error)


def path_of(value):
    return Path(bpy.path.abspath(value)).resolve()


def inspect(settings):
    inspection.clear()
    preview.clear()
    source = path_of(settings.source)
    info = edit_gil.run(SimpleNamespace(source=source, inspect=True, find=settings.find))
    inspection.update(info, path=source, field=settings.source, query=settings.find)
    settings.page = 1


def edit(context, output=None):
    settings = context.window_manager.mg_gil
    source = path_of(settings.source)
    if inspection.get('path') != source:
        raise ValueError("请先检查源存档")
    args = SimpleNamespace(source=source, inspect=False, mode=settings.mode, request=None,
                           gia=None, entity_id=None, at=[], dry_run=True, out=None, verify=None)
    if args.mode in ('gil-place', 'gil-move'):
        args.at = [tuple(settings.pose)]
        if args.mode == 'gil-place':
            args.at.extend(tuple(p.values) for p in settings.extra)
        if not all(math.isfinite(v) for row in args.at for v in row):
            raise ValueError("坐标或角度无效")
    with tempfile.TemporaryDirectory() as tmp:
        if args.mode == 'gil-move':
            args.entity_id = int(settings.entity)
        elif settings.geometry:
            path = path_of(settings.geometry)
            if path.suffix.lower() == '.gia':
                args.gia = path
            elif path.suffix.lower() in ('.json', '.request'):
                args.request = path
            else:
                raise ValueError("仅支持 .gia、.request 或 .json")
        else:
            doc = get_document(context, context.scene.mg_selected, settings.title)
            args.request = Path(tmp) / 'scene.request'
            args.request.write_text(json.dumps(doc, allow_nan=False), encoding='utf-8')

        plan = edit_gil.run(args)
        if plan['source_sha256'] != inspection['source_sha256']:
            raise ValueError("源存档已变化，请重新检查")
        if output is None:
            preview.clear()
            preview.update(plan)
            return
        if plan != preview:
            raise ValueError("编辑内容已变化，请重新预览")
        args.out, args.dry_run = output, False
        saved = edit_gil.run(args)
        args.out, args.verify = None, output
        verified = edit_gil.run(args)
        if saved != verified or saved != dict(plan, dry_run=False):
            raise ValueError("副本与预览不一致，请勿使用此副本")


class MG_OT_gil_action(bpy.types.Operator):
    bl_idname = "miliastra.gil_action"
    bl_label = "存档操作"
    action: EnumProperty(items=[(key, label, "") for key, label in (
        ('INSPECT', "只读检查"), ('PREVIEW', "预览"), ('ADD', "添加位置"),
        ('REMOVE', "移除位置"), ('PICK', "选择实体"))])
    index: IntProperty()

    def execute(self, context):
        s = context.window_manager.mg_gil
        preview.clear()
        try:
            if self.action == 'INSPECT':
                inspect(s)
            elif self.action == 'PREVIEW':
                edit(context)
            elif self.action == 'ADD':
                s.extra.add().values = s.pose
            elif self.action == 'REMOVE':
                s.extra.remove(self.index)
            elif self.action == 'PICK':
                item = inspection['matches'][self.index]
                s.entity = str(item['id'])
                s.pose = item['at']
        except ERRORS as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class MG_OT_gil_save(bpy.types.Operator, ExportHelper):
    bl_idname = "miliastra.gil_save"
    bl_label = "另存并校验 GIL 副本"
    filename_ext = ".gil"
    filter_glob: StringProperty(default="*.gil", options={'HIDDEN'})
    filepath: StringProperty(subtype='FILE_PATH', default='edited.gil')

    def execute(self, context):
        try:
            edit(context, path_of(self.filepath))
        except ERRORS as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, "GIL 副本已通过离线回读校验，未做游戏内验证")
        return {'FINISHED'}


def button(ui, action, text, index=0):
    op = ui.operator("miliastra.gil_action", text=text)
    op.action, op.index = action, index


def draw_pose(ui, owner, field):
    row = ui.row(align=True)
    for i, label in enumerate(('X', 'Y', 'Z', '角度')):
        row.prop(owner, field, index=i, text=label)


class MG_PT_gil(bpy.types.Panel):
    bl_idname = "MG_PT_gil"
    bl_label = "GIL 存档副本"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Miliastra"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        ui = self.layout
        s = context.window_manager.mg_gil
        ui.prop(s, 'source')
        ui.prop(s, 'find')
        button(ui, 'INSPECT', "只读检查与搜索")
        if not s.source or inspection.get('field') != s.source:
            return
        counts = inspection['before']
        ui.label(text=f"版本 {inspection['editor_version']} · 模板 {counts['templates']} · 实体 {counts['scene']}")
        ui.prop(s, 'mode')
        if s.mode == 'gil-move':
            if inspection['query'] == s.find:
                matches = inspection['matches']
                row = ui.row()
                row.label(text=f"匹配 {inspection['match_count']} · 显示前 {len(matches)} 项")
                if len(matches) > 5:
                    row.prop(s, 'page')
                start = min(s.page - 1, max(0, (len(matches) - 1) // 5)) * 5
                for i, item in enumerate(matches[start:start+5], start):
                    row = ui.row()
                    row.enabled = item['static'] and 'at' in item
                    button(row, 'PICK', f"{item['name']} · {item['id']}", i)
            ui.prop(s, 'entity')
        else:
            ui.prop(s, 'geometry')
            if not s.geometry:
                ui.prop(context.scene, 'mg_selected')
                if s.mode != 'gil-scene':
                    ui.prop(s, 'title')
                ui.label(text="面板物件 · 世界坐标" if s.mode == 'gil-scene' else "面板物件 · 世界原点为元件枢轴")
        if s.mode in ('gil-place', 'gil-move'):
            ui.label(text="游戏坐标（米）· Y 向上 · 绕 Y 绝对角度（°）")
            draw_pose(ui, s, 'pose')
            if s.mode == 'gil-place':
                for i, pose in enumerate(s.extra):
                    box = ui.box()
                    draw_pose(box, pose, 'values')
                    button(box, 'REMOVE', "移除此位置", i)
                button(ui, 'ADD', "添加放置位置")
        button(ui, 'PREVIEW', "预览变更")
        if preview.get('mode') != s.mode:
            return
        box = ui.box()
        box.label(text="上次预览 · 存档或修改变化后需重新预览")
        for key, label in [('templates', '模板'), ('scene', '实体'),
                           ('template_decorations', '模板装饰'), ('scene_decorations', '实例装饰')]:
            if counts[key] != preview['after'][key]:
                box.label(text=f"{label}   {counts[key]} → {preview['after'][key]}")
        if preview['prefab_id']:
            box.label(text=f"元件 ID   {preview['prefab_id']}")
        ids = preview['scene_ids']
        if ids:
            box.label(text=f"实体 ID   {ids[0]}" + (f" 等 {len(ids)} 项" if len(ids) > 1 else ""))
        box.label(text="变更区段   " + (", ".join(map(str, preview['changed_sections'])) or "无变化"))
        ui.operator("miliastra.gil_save")


def register(document, panel_id):
    global get_document
    get_document = document
    MG_PT_gil.bl_parent_id = panel_id
    for cls in (MG_GilPose, MG_GilSettings, MG_OT_gil_action, MG_OT_gil_save, MG_PT_gil):
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.mg_gil = PointerProperty(type=MG_GilSettings, options={'SKIP_SAVE'})
