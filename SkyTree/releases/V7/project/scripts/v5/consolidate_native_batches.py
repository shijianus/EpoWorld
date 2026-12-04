"""Consolidate safe native V5 mesh islands without saving or rendering.

Call apply(bpy, root=None) after refine_art_and_structure.apply().

Scope: V4 bay shingles, deck boards and roof shells with the same parent,
material slots and editable bevel settings; and ordinary Grass_NN_NNN tufts.
The nearest 80 eligible tufts within 18m remain independently wind animated.
Other grass is explicitly frozen at frame 1 and grouped into 12m cells.
Only the recognised ENV wind rotation is allowed to be frozen. Any other
object animation, shape key, visibility driver or deforming modifier is a
reason to keep the source intact. Main wood, openings, furniture, weather,
snow and the V5 leaf canopy are outside this module's candidate whitelist.

No Boolean, weld, decimate or modifier application is performed. Each original
mesh remains a disconnected editable mesh island. Donors are removed only
after their new batch, attributes, materials and retained modifier exist.
"""

from array import array
from collections import defaultdict
import hashlib
import json
import math
import re

from mathutils import Matrix, Vector


VERSION = 'V5_Native_Batches_2026_12_01_A'
CELL_SIZE = 12.0
NEAR_RADIUS = 18.0
LIVE_NEAR_GRASS = 80
BAY_PATTERN = re.compile(r'^V4_Bay_(\d{2})_(Shingle|DeckBoard|RoofShell)(?:_|$)')
GRASS_PATTERN = re.compile(r'^Grass_\d+_\d+(?:\.\d+)?$')
RESERVED_ATTRIBUTES = {'position', 'material_index', 'sharp_face', 'sharp_edge'}
VISIBLE_PROPERTIES = (
    'hide_render', 'hide_viewport', 'visible_camera', 'visible_diffuse',
    'visible_glossy', 'visible_transmission', 'visible_volume_scatter',
    'visible_shadow', 'display_type', 'show_wire', 'show_all_edges',
)


def _serial(value):
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    try:
        return list(value)
    except TypeError:
        return str(value)


def _matrix_rows(matrix):
    return [[round(float(v), 9) for v in row] for row in matrix]


def _animation_reason(obj, allow_env_wind=False):
    """Return a reason to preserve the object, plus recognised wind count."""
    animation = obj.animation_data
    wind_count = 0
    if animation:
        if animation.action or len(animation.nla_tracks):
            return 'object action or NLA', 0
        for curve in animation.drivers:
            driver = curve.driver
            allowed = (
                allow_env_wind and curve.data_path == 'rotation_euler'
                and curve.array_index in (0, 1) and driver.type == 'SCRIPTED'
                and len(driver.variables) > 0
            )
            for var in driver.variables:
                allowed = allowed and var.type == 'SINGLE_PROP'
                for target in var.targets:
                    allowed = allowed and target.id is not None and target.id.name == 'ENV_Control'
                    allowed = allowed and target.data_path in ('["wind_strength"]', '["wind_direction"]')
            if not allowed:
                return 'unrecognised object driver: ' + curve.data_path, wind_count
            wind_count += 1
    if obj.data.animation_data:
        data_animation = obj.data.animation_data
        if data_animation.action or len(data_animation.drivers) or len(data_animation.nla_tracks):
            return 'mesh datablock animation', wind_count
    return None, wind_count


def _modifier_signature(obj):
    """Keep zero or one ordinary BEVEL; reject deformation and custom profiles."""
    modifiers = list(obj.modifiers)
    if not modifiers:
        return [], None
    if len(modifiers) != 1 or modifiers[0].type != 'BEVEL':
        return None, 'modifier stack is not zero/one BEVEL'
    modifier = modifiers[0]
    if modifier.limit_method not in {'ANGLE', 'NONE'}:
        return None, 'BEVEL uses vertex groups or edge weights'
    if getattr(modifier, 'profile_type', 'SUPERELLIPSE') == 'CUSTOM':
        return None, 'custom BEVEL profile'
    # Isotropic object-space bevels can be retained after rigid transforms.
    # Applying a scaled local transform would change the bevel's physical size.
    scale = obj.matrix_basis.to_3x3().to_scale()
    if any(abs(float(s) - 1) > 1e-5 for s in scale) or obj.matrix_basis.to_3x3().determinant() < 0:
        return None, 'non-unit local scale with editable BEVEL'
    values = {}
    for prop in modifier.bl_rna.properties:
        key = prop.identifier
        if key in {'rna_type', 'name', 'type'} or prop.is_readonly:
            continue
        if prop.type in {'BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'}:
            values[key] = _serial(getattr(modifier, key))
    return [('BEVEL', values)], None


def _active_nodes(material):
    if not material or not material.use_nodes:
        return set()
    outputs = [n for n in material.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
    stack, seen = list(outputs), set()
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        for socket in node.inputs:
            for link in socket.links:
                stack.append(link.from_node)
    return seen


def _material_plan(material):
    """Preserve source Generated/default-Object coordinates as vertex data."""
    plan = {'generated': False, 'object': False}
    active = _active_nodes(material)
    for node in active:
        if node.type == 'OBJECT_INFO':
            return None, 'object-dependent Object Info shader'
        if node.type == 'ATTRIBUTE' and getattr(node, 'attribute_type', 'GEOMETRY') != 'GEOMETRY':
            return None, 'object/instancer attribute shader'
        if node.type != 'TEX_COORD':
            continue
        for output in node.outputs:
            if not any(link.to_node in active for link in output.links):
                continue
            if output.name == 'Generated':
                plan['generated'] = True
            elif output.name == 'Object' and node.object is None:
                plan['object'] = True
            elif output.name in {'Normal', 'Reflection'}:
                return None, 'object-space normal/reflection coordinate shader'
    return plan, None


def _compatible_source(obj, allow_env_wind=False):
    if obj.type != 'MESH' or obj.data.shape_keys:
        return None, 'not a plain mesh / has shape keys'
    if not len(obj.data.vertices) or not len(obj.data.polygons):
        return None, 'empty or non-surface mesh'
    if obj.library or obj.data.library:
        return None, 'linked library data'
    if obj.constraints or obj.children:
        return None, 'constraints or children need original object identity'
    if obj.hide_render or obj.hide_viewport or obj.hide_get():
        return None, 'hidden source'
    if getattr(obj.data, 'has_custom_normals', False):
        return None, 'custom split normals'
    reason, winds = _animation_reason(obj, allow_env_wind)
    if reason:
        return None, reason
    if allow_env_wind:
        ancestor = obj.parent
        while ancestor:
            if ancestor.constraints:
                return None, 'animated/constrained grass ancestor'
            animation = ancestor.animation_data
            if animation and (animation.action or len(animation.drivers) or len(animation.nla_tracks)):
                return None, 'animated grass ancestor'
            ancestor = ancestor.parent
    modifiers, reason = _modifier_signature(obj)
    if reason:
        return None, reason
    uv_names = {uv.name for uv in obj.data.uv_layers}
    # Do not silently discard weights, vertex colours or other authored data.
    # The current source roof boards and grass contain none of those extras.
    for attr in obj.data.attributes:
        if attr.name.startswith('.') or attr.name in RESERVED_ATTRIBUTES or attr.name in uv_names:
            continue
        return None, 'additional authored mesh attribute: ' + attr.name
    if len(obj.vertex_groups):
        return None, 'vertex groups'
    plans = []
    for slot in obj.material_slots:
        if slot.material is None:
            return None, 'empty material slot'
        plan, reason = _material_plan(slot.material)
        if reason:
            return None, reason
        plans.append(plan)
    return {'modifiers': modifiers, 'wind_driver_count': winds, 'coordinate_plans': plans}, None


def _visibility_signature(obj):
    values = {name: _serial(getattr(obj, name)) for name in VISIBLE_PROPERTIES if hasattr(obj, name)}
    values['color'] = list(obj.color)
    values['pass_index'] = obj.pass_index
    return values


def _key(obj, compatible, semantic, parent_name=None):
    materials = [slot.material.name_full if slot.material else None for slot in obj.material_slots]
    value = {
        'semantic': semantic, 'parent': parent_name,
        'materials': materials, 'modifiers': compatible['modifiers'],
        'visibility': _visibility_signature(obj),
        'uv_names': [uv.name for uv in obj.data.uv_layers],
        'active_uv': obj.data.uv_layers.active_index if obj.data.uv_layers else -1,
    }
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def _route_points(bpy):
    camera = bpy.data.objects.get('FP_Start')
    if camera and camera.animation_data and camera.animation_data.action:
        curves = {fc.array_index: fc for fc in camera.animation_data.action.fcurves if fc.data_path == 'location'}
        if 0 in curves and 1 in curves:
            frames = sorted({float(k.co.x) for fc in curves.values() for k in fc.keyframe_points if k.co.x >= 5001})
            if frames:
                stride = max(1, len(frames) // 64)
                frames = sorted(set(frames[::stride] + [frames[-1]]))
                parent_matrix = camera.parent.matrix_world @ camera.matrix_parent_inverse if camera.parent else Matrix.Identity(4)
                points = []
                for frame in frames:
                    point = Vector(tuple(curves[i].evaluate(frame) if i in curves else camera.location[i] for i in range(3)))
                    world = parent_matrix @ point
                    points.append((float(world.x), float(world.y)))
                return points, 'Existing FP_Start location action, sampled deterministically from frame 5001 onward.'
    return [(0, -18), (0, -6), (0, -.9)], 'Fallback central approach segment; no camera animation was modified.'


def _route_distance(point, route):
    px, py = point
    best = float('inf')
    for (ax, ay), (bx, by) in zip(route, route[1:]):
        dx, dy = bx - ax, by - ay
        denominator = dx * dx + dy * dy
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / denominator)) if denominator else 0
        best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
    return best


def _coordinate_material(bpy, material, plan, cache):
    if material is None or not any(plan.values()):
        return material
    key = (material.name_full, plan['generated'], plan['object'])
    if key in cache:
        return cache[key]
    clone = material.copy()
    clone.name = 'V5_Batch_' + material.name
    clone['v5_source_material'] = material.name
    clone['v5_coordinate_preservation'] = 'Original per-island Generated/Object coordinates carried as mesh point attributes.'
    nt = clone.node_tree
    attributes = {}
    for kind, enabled in plan.items():
        if enabled:
            node = nt.nodes.new('ShaderNodeAttribute')
            node.name = 'V5_Source_' + kind
            node.attribute_name = 'v5_source_' + kind
            attributes[kind] = node.outputs['Vector']
    for node in list(nt.nodes):
        if node.type != 'TEX_COORD':
            continue
        for output_name, kind in (('Generated', 'generated'), ('Object', 'object')):
            if kind not in attributes or (kind == 'object' and node.object is not None):
                continue
            for link in list(node.outputs[output_name].links):
                destination = link.to_socket
                nt.links.remove(link)
                nt.links.new(attributes[kind], destination)
    cache[key] = clone
    return clone


def _copy_modifiers(source_spec, destination):
    for kind, properties in source_spec:
        modifier = destination.modifiers.new('V5 Editable Shared Bevel', kind)
        for key, value in properties.items():
            setattr(modifier, key, value)


def _merge_group(bpy, name, items, parent, output_world, collection, static_grass, material_cache):
    """Build completely, then remove donors. Failures leave sources intact."""
    donors = [row['object'] for row in items]
    first = donors[0]
    compatible = items[0]['compatible']
    inverse = output_world.inverted()
    vertices, faces, loose_edges, material_indices, smooth = [], [], [], [], []
    sharp_edges, seam_edges = [], []
    source_generated, source_object, source_faces = [], [], []
    uv_values = {uv.name: [] for uv in first.data.uv_layers}
    source_rows = []
    for source_id, row in enumerate(items):
        obj, world = row['object'], row['matrix']
        data = obj.data
        transform = inverse @ world
        reverse = transform.to_3x3().determinant() < 0
        offset = len(vertices)
        coords = [v.co.copy() for v in data.vertices]
        lo = Vector(tuple(min(v[i] for v in coords) for i in range(3)))
        hi = Vector(tuple(max(v[i] for v in coords) for i in range(3)))
        size = hi - lo
        for co in coords:
            vertices.append(tuple(transform @ co))
            source_object.append(tuple(co))
            source_generated.append(tuple((co[i] - lo[i]) / size[i] if abs(size[i]) > 1e-9 else .5 for i in range(3)))
        for edge in data.edges:
            pair = tuple(offset + i for i in edge.vertices)
            if edge.is_loose:
                loose_edges.append(pair)
            if getattr(edge, 'use_edge_sharp', False):
                sharp_edges.append(tuple(sorted(pair)))
            if edge.use_seam:
                seam_edges.append(tuple(sorted(pair)))
        for poly in data.polygons:
            loops = list(poly.loop_indices)
            indices = list(poly.vertices)
            if reverse:
                loops.reverse()
                indices.reverse()
            faces.append(tuple(offset + i for i in indices))
            material_indices.append(poly.material_index)
            smooth.append(poly.use_smooth)
            source_faces.append(source_id)
            for uv_name in uv_values:
                layer = data.uv_layers[uv_name]
                uv_values[uv_name].extend(tuple(layer.data[i].uv) for i in loops)
        source_rows.append({
            'name': obj.name, 'parent': obj.parent.name if obj.parent else None,
            'frame_1_matrix_world': _matrix_rows(world), 'mesh': data.name,
            'vertices': len(data.vertices), 'polygons': len(data.polygons),
            'frozen_env_wind_drivers': row['compatible']['wind_driver_count'] if static_grass else 0,
            'source_radius_m': round(row.get('radius', 0), 6) if static_grass else None,
        })
    new_data = bpy.data.meshes.new(name + '_Mesh')
    new_obj = None
    try:
        new_data.from_pydata(vertices, loose_edges, faces)
        new_data.update()
        for i, poly in enumerate(new_data.polygons):
            poly.material_index = material_indices[i]
            poly.use_smooth = smooth[i]
        sharp_set, seam_set = set(sharp_edges), set(seam_edges)
        if sharp_set or seam_set:
            for edge in new_data.edges:
                pair = tuple(sorted(edge.vertices))
                if hasattr(edge, 'use_edge_sharp'):
                    edge.use_edge_sharp = pair in sharp_set
                edge.use_seam = pair in seam_set
        for uv_name, values in uv_values.items():
            layer = new_data.uv_layers.new(name=uv_name)
            layer.data.foreach_set('uv', array('f', (v for pair in values for v in pair)))
        if new_data.uv_layers:
            new_data.uv_layers.active_index = first.data.uv_layers.active_index
        for attr_name, values in (('v5_source_generated', source_generated), ('v5_source_object', source_object)):
            attr = new_data.attributes.new(attr_name, 'FLOAT_VECTOR', 'POINT')
            attr.data.foreach_set('vector', array('f', (v for xyz in values for v in xyz)))
        source_attr = new_data.attributes.new('v5_source_island', 'INT', 'FACE')
        source_attr.data.foreach_set('value', source_faces)
        for slot, plan in zip(first.material_slots, compatible['coordinate_plans']):
            new_data.materials.append(_coordinate_material(bpy, slot.material, plan, material_cache))
        new_obj = bpy.data.objects.new(name, new_data)
        collection.objects.link(new_obj)
        new_obj.parent = parent
        new_obj.matrix_parent_inverse = Matrix.Identity(4)
        new_obj.matrix_world = output_world
        for prop in VISIBLE_PROPERTIES:
            if hasattr(first, prop) and hasattr(new_obj, prop):
                setattr(new_obj, prop, getattr(first, prop))
        new_obj.color = first.color
        new_obj.pass_index = first.pass_index
        _copy_modifiers(compatible['modifiers'], new_obj)
        new_obj['v5_native_batch'] = True
        new_obj['v5_static_grass'] = static_grass
        bay_kind = BAY_PATTERN.match(first.name)
        new_obj['v5_batch_kind'] = 'grass' if static_grass else {
            'Shingle': 'shingles', 'DeckBoard': 'deck_boards', 'RoofShell': 'roof_shells',
        }.get(bay_kind.group(2) if bay_kind else '', 'bay_parts')
        new_obj['v5_source_count'] = len(donors)
        new_obj['v5_source_names_json'] = json.dumps([obj.name for obj in donors], ensure_ascii=False)
        new_obj['v5_semantics'] = 'Frame-1 static grass mesh islands' if static_grass else 'Editable carpentry mesh islands; shared live BEVEL is retained, never applied.'
        new_obj['v5_snapshot_frame'] = 1
        # Construction consistency is checked before the destructive handoff;
        # no re-open, scene render or broad acceptance pass is involved.
        if len(new_data.vertices) != len(vertices) or len(new_data.polygons) != len(faces):
            raise RuntimeError('New batch mesh did not receive all source topology.')
    except Exception:
        if new_obj is not None:
            bpy.data.objects.remove(new_obj, do_unlink=True)
        if new_data.users == 0:
            bpy.data.meshes.remove(new_data)
        raise
    old_data = {obj.data for obj in donors}
    for obj in donors:
        bpy.data.objects.remove(obj, do_unlink=True)
    for data in old_data:
        if data.users == 0:
            bpy.data.meshes.remove(data)
    return {
        'batch': new_obj.name, 'kind': 'static_grass' if static_grass else 'editable_bay_parts',
        'parent': parent.name if parent else None, 'source_count': len(donors),
        'source_objects': source_rows, 'vertices': len(new_data.vertices),
        'polygons': len(new_data.polygons), 'island_id_attribute': 'v5_source_island',
        'preserved_editable_bevel': compatible['modifiers'],
        'source_materials': [slot.material.name if slot.material else None for slot in new_obj.material_slots],
        'mesh_islands_welded': False,
    }


def apply(bpy, root=None):
    """Consolidate in memory and return exact construction records; never save."""
    scene = bpy.context.scene
    if scene.get('V5_Native_Batches') == VERSION:
        return {'version': VERSION, 'status': 'already_applied', 'master_saved_by_module': False}
    saved_frame, saved_subframe = scene.frame_current, scene.frame_subframe
    scene.frame_set(1)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    before = {'objects': len(scene.objects), 'mesh_objects': sum(o.type == 'MESH' for o in scene.objects)}
    skipped, roof_groups, grass_rows = [], defaultdict(list), []
    material_cache = {}
    report = {'version': VERSION, 'status': 'applied', 'before': before, 'batches': [], 'failed_batches': []}
    try:
        for obj in list(scene.objects):
            bay = BAY_PATTERN.match(obj.name)
            grass = GRASS_PATTERN.match(obj.name)
            if not bay and not grass:
                continue
            if grass and not any(c.name == 'PROPS' for c in obj.users_collection):
                continue
            compatible, reason = _compatible_source(obj, allow_env_wind=bool(grass))
            if reason:
                skipped.append({'object': obj.name, 'reason': reason})
                continue
            world = obj.evaluated_get(depsgraph).matrix_world.copy()
            row = {'object': obj, 'compatible': compatible, 'matrix': world}
            if bay:
                semantic = 'Bay%s_%s' % (bay.group(1), bay.group(2))
                key = _key(obj, compatible, semantic, obj.parent.name if obj.parent else None)
                roof_groups[key].append(row)
            else:
                point = world.translation
                row['radius'] = math.hypot(point.x, point.y)
                row['point'] = (float(point.x), float(point.y))
                grass_rows.append(row)
        for key, rows in sorted(roof_groups.items()):
            if len(rows) < 2:
                continue
            rows.sort(key=lambda row: row['object'].name)
            first = rows[0]['object']
            semantic = json.loads(key)['semantic']
            token = hashlib.sha1(key.encode()).hexdigest()[:8]
            output_world = first.parent.matrix_world.copy() if first.parent else Matrix.Identity(4)
            collection = next((c for c in first.users_collection if c.name == 'TREEHOUSE'), first.users_collection[0])
            try:
                report['batches'].append(_merge_group(bpy, 'V5_Batch_' + semantic + '_' + token, rows,
                    first.parent, output_world, collection, False, material_cache))
            except Exception as error:
                report['failed_batches'].append({'kind': 'bay', 'sources': [r['object'].name for r in rows], 'reason': str(error), 'sources_preserved': True})

        route, route_note = _route_points(bpy)
        near = [row for row in grass_rows if row['radius'] <= NEAR_RADIUS]
        near.sort(key=lambda row: (round(_route_distance(row['point'], route), 7), round(row['radius'], 7), row['object'].name))
        live = near[:LIVE_NEAR_GRASS]
        live_names = {row['object'].name for row in live}
        grass_groups = defaultdict(list)
        static_near, static_far = 0, 0
        for row in grass_rows:
            obj = row['object']
            if obj.name in live_names:
                obj['v5_native_wind_priority'] = 'Preserved near-route independent grass wind.'
                continue
            x, y = row['point']
            cell = (math.floor(x / CELL_SIZE), math.floor(y / CELL_SIZE))
            row['cell'] = cell
            semantic = 'GrassCell_%d_%d' % cell
            key = _key(obj, row['compatible'], semantic)
            grass_groups[key].append(row)
        grass_parent = None
        props = bpy.data.collections.get('PROPS')
        for key, rows in sorted(grass_groups.items()):
            if grass_parent is None:
                grass_parent = bpy.data.objects.new('V5_StaticGrass_Batches', None)
                props.objects.link(grass_parent)
                grass_parent.empty_display_size = .4
                grass_parent['v5_semantics'] = 'Static frame-1 grass outside the 80 retained near-route animated tufts.'
            rows.sort(key=lambda row: row['object'].name)
            gx, gy = rows[0]['cell']
            token = hashlib.sha1(key.encode()).hexdigest()[:8]
            matrix = Matrix.Translation(((gx + .5) * CELL_SIZE, (gy + .5) * CELL_SIZE, 0))
            try:
                result = _merge_group(bpy, 'V5_GrassCell_%d_%d_%s' % (gx, gy, token), rows,
                                      grass_parent, matrix, props, True, material_cache)
                report['batches'].append(result)
                static_near += sum(row['radius'] <= NEAR_RADIUS for row in rows)
                static_far += sum(row['radius'] > NEAR_RADIUS for row in rows)
            except Exception as error:
                report['failed_batches'].append({'kind': 'grass', 'sources': [r['object'].name for r in rows], 'reason': str(error), 'sources_preserved': True})
        bpy.context.view_layer.update()
        scene['V5_Native_Batches'] = VERSION
        report.update({
            'after': {'objects': len(scene.objects), 'mesh_objects': sum(o.type == 'MESH' for o in scene.objects)},
            'object_reduction': before['objects'] - len(scene.objects),
            'batches_created': len(report['batches']),
            'donor_objects_consolidated': sum(b['source_count'] for b in report['batches']),
            'near_grass_radius_m': NEAR_RADIUS, 'grass_cell_size_m': CELL_SIZE,
            'eligible_near_grass_count': len(near), 'priority_live_near_grass_count': len(live),
            'priority_live_near_grass_names': sorted(live_names),
            'near_grass_frozen_into_batches': static_near, 'far_grass_frozen_into_batches': static_far,
            'live_grass_selection': route_note + ' Sort by route distance, then radius, then object name; no random selection.',
            'skipped_or_individually_retained': skipped,
            'material_coordinate_copies': [{'source': key[0], 'batch_material': value.name,
                                           'generated': key[1], 'object': key[2]} for key, value in material_cache.items()],
            'scope': 'Only whitelist bay roof/deck pieces and ordinary numbered grass tufts.',
            'preserved': ['Main wood and tree roots', 'Door/window/furniture/shared interface geometry',
                          'V5 main leaf crown and its native wind/season/frost controls',
                          'Weather and snow objects', 'All unrecognised drivers, actions, constraints and shape keys'],
            'static_grass_policy': 'V5 native-editor performance choice: eligible grass beyond the 80 near-route priority tufts uses its real frame-1 matrix; colour/season materials remain live. Singleton cells are also static; unsupported objects stay original and are listed.',
            'editable_geometry': 'Disconnected original mesh islands, source-name records and v5_source_island FACE INT; no welding or geometric simplification.',
            'bevel_policy': 'Zero/one identical BEVEL per matched batch; retained editable, never applied.',
            'master_saved_by_module': False, 'rendered_by_module': False,
            'limitations': ['No universal viewport FPS is claimed.', 'These exact merge counts are construction records, not a scene-wide acceptance or collision report.'],
        })
        return report
    finally:
        scene.frame_set(saved_frame, subframe=saved_subframe)
