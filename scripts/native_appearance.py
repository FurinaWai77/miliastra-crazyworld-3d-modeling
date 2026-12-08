"""Plugin-free native-asset appearance preview; never changes export fields."""
import bpy


def apply_native_appearance(root, appearance, cache):
    """Set a cached per-appearance collection, preserving source assets and mesh data.

    Return unsupported fields so callers can report approximations explicitly.
    """
    base_name = root.get('miliastra_preview_base_collection')
    base = bpy.data.collections.get(base_name) if base_name else root.instance_collection
    if base is None:
        raise ValueError(f'Native preview collection missing for {root.name}')
    root['miliastra_preview_base_collection'] = base.name
    app = appearance or {}
    color_on = bool(app.get('custom_color_enabled'))
    material_on = bool(app.get('custom_material_enabled'))
    argb = int(app.get('color_argb', 0xFFFFFFFF)) & 0xffffffff
    blend = int(app.get('blend_mode', 6700))
    fill = int(app.get('fill_material', 0)) if material_on else None
    unsupported = []
    if color_on and blend not in (6700, 6701):
        unsupported.append(f'blend_mode {blend}')
        color_on = False
    if material_on and fill not in (6710, 6711):
        unsupported.append(f'fill_material {fill}')
        material_on = False
    if not color_on and not material_on:
        root.instance_collection = base
        return unsupported

    key = (base.name, argb if color_on else None, blend if color_on else None, fill if material_on else None)
    if key in cache:
        root.instance_collection = cache[key]
        return unsupported

    tint = tuple(((argb >> shift) & 255) / 255.0 for shift in (16, 8, 0)) if color_on else (1.0, 1.0, 1.0)
    strength = ((argb >> 24) & 255) / 255.0
    collections, objects, materials = {}, {}, {}
    fill_mat = _fill_material(fill, tint) if material_on else None

    def clone_collection(source):
        if source in collections:
            return collections[source]
        target = bpy.data.collections.new(source.name + '_appearance')
        collections[source] = target
        for child in source.children:
            target.children.link(clone_collection(child))
        for original in source.objects:
            duplicate = objects.get(original)
            if duplicate is None:
                duplicate = original.copy()
                objects[original] = duplicate
                if original.instance_type == 'COLLECTION' and original.instance_collection:
                    duplicate.instance_collection = clone_collection(original.instance_collection)
                for index, slot in enumerate(original.material_slots):
                    original_mat = slot.material
                    if original_mat is None:
                        continue
                    if fill_mat is not None:
                        new_mat = fill_mat
                    else:
                        new_mat = materials.get(original_mat)
                        if new_mat is None:
                            new_mat = original_mat.copy()
                            _tint_material(new_mat, tint, strength, blend)
                            materials[original_mat] = new_mat
                    duplicate.material_slots[index].link = 'OBJECT'
                    duplicate.material_slots[index].material = new_mat
            target.objects.link(duplicate)
        return target

    variant = clone_collection(base)
    for original, duplicate in objects.items():
        if original.parent in objects:
            duplicate.parent = objects[original.parent]
            duplicate.matrix_parent_inverse = original.matrix_parent_inverse.copy()
            duplicate.matrix_basis = original.matrix_basis.copy()
    cache[key] = variant
    root.instance_collection = variant
    return unsupported


def _tint_material(material, tint, strength, blend):
    material.use_nodes = True
    tree = material.node_tree
    for shader in [node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED']:
        base = shader.inputs.get('Base Color')
        if base is None:
            continue
        mix = tree.nodes.new('ShaderNodeMixRGB')
        mix.label = 'Native preview color'
        mix.blend_type = 'MIX' if blend == 6700 else 'MULTIPLY'
        mix.inputs[0].default_value = strength
        mix.inputs[2].default_value = (*tint, 1.0)
        if base.is_linked:
            source = base.links[0].from_socket
            tree.links.remove(base.links[0])
            tree.links.new(source, mix.inputs[1])
        else:
            mix.inputs[1].default_value = base.default_value
        tree.links.new(mix.outputs[0], base)


def _fill_material(fill, tint):
    mat = bpy.data.materials.new('NativePreview_Ice' if fill == 6710 else 'NativePreview_Petrified')
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    noise = tree.nodes.new('ShaderNodeTexNoise')
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    tree.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    tree.links.new(ramp.outputs['Color'], shader.inputs['Base Color'])
    if fill == 6710:
        scale, detail, roughness = 7.0, 5.0, 0.65
        stops = [(0.25, (0.05, 0.35, 0.65)), (0.75, (0.8, 0.96, 1.0))]
        shader.inputs['Roughness'].default_value = 0.18
        shader.inputs['Metallic'].default_value = 0.08
        transmission = shader.inputs.get('Transmission Weight') or shader.inputs.get('Transmission')
        if transmission:
            transmission.default_value = 0.25
        shader.inputs['IOR'].default_value = 1.33
    else:
        scale, detail, roughness = 4.5, 8.0, 0.8
        stops = [(0.28, (0.08, 0.09, 0.1)), (0.48, (1.0, 0.35, 0.04)),
                 (0.53, (0.15, 0.16, 0.17)), (0.62, (0.48, 0.5, 0.52))]
        shader.inputs['Roughness'].default_value = 0.82
        shader.inputs['Metallic'].default_value = 0.0
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = detail
    noise.inputs['Roughness'].default_value = roughness
    elements = ramp.color_ramp.elements
    elements[0].position, elements[1].position = stops[0][0], stops[-1][0]
    elements[0].color = tuple(stops[0][1][i] * tint[i] for i in range(3)) + (1.0,)
    elements[1].color = tuple(stops[-1][1][i] * tint[i] for i in range(3)) + (1.0,)
    for position, color in stops[1:-1]:
        elements.new(position).color = tuple(color[i] * tint[i] for i in range(3)) + (1.0,)
    return mat
