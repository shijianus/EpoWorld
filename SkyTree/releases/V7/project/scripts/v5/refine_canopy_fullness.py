"""Focused V5 canopy-volume correction based on the actual Eevee hero.

Call apply(bpy, package_root) on the saved V5 scene. This module never opens,
saves, exports or renders a file. No main wood, house, interior, route or
weather object is changed. It preserves all 10,528 leaf IDs and their topology.

The first V5 production image exposed thin horizontal fans, isolated top pads
and too much uncovered primary wood. This pass broadens and folds the existing
closed leaves, distributes their attached short stems through real vertical
depth, and connects middle/top foliage layers. It does not add filler spheres
or floating opaque shells. Short-stem ring displacements and leaf-base shifts
use the same piecewise-linear function, so every leaf keeps its attachment.
"""

from array import array
from pathlib import Path
import json
import math

from mathutils import Vector, Matrix, Quaternion


VERSION = 'V5_Canopy_Fullness_2026_12_01_A'
UP = Vector((0, 0, 1))
RIM_T = (0, .30, .72, 1, .72, .30, .51, .51)
RIM_SIDE = (0, .86, .73, 0, .73, .86, 0, 0)
STEM_SPREAD = (-1.20, .85, -.42, 1.35, -.80, .52, -1.05, 1.08, -.12, .92)
PITCH = (-.65, .50, .80, -.40, .25, -.78, .65)


def _vectors(data):
    flat = array('f', [0]) * (len(data) * 3)
    data.foreach_get('co', flat)
    return [Vector(flat[i:i + 3]) for i in range(0, len(flat), 3)]


def _write_vectors(data, coordinates, field='co'):
    data.foreach_set(field, array('f', (float(v) for point in coordinates for v in point)))


def _round(vector):
    return [round(float(v), 5) for v in vector]


def _spread(crown_index, branch_index, shoot_index):
    offset = STEM_SPREAD[(shoot_index + 2 * (branch_index % 3) + crown_index % 2) % 10]
    if crown_index >= 15:
        return offset * .90 - .42  # Top pads acquire a real descending fringe.
    if crown_index >= 11:
        return offset + .42        # The middle canopy reaches into that fringe.
    return offset


def _stem_shift(t, amplitude):
    # The existing short stem has five rings. Match their actual linear tube
    # segments, not an unattached analytic curve between those sparse rings.
    scaled = max(0, min(1, t)) * 4
    index = min(3, int(math.floor(scaled)))
    fraction = scaled - index
    amount = ((index / 4) ** 2 * (1 - fraction) + ((index + 1) / 4) ** 2 * fraction) * amplitude
    return UP * amount


def _leaf_map(obj):
    data = obj.data
    id_attr = data.attributes.get('v5_leaf_id')
    group_attr = data.attributes.get('v5_leaf_group')
    if id_attr is None or group_attr is None or id_attr.domain != 'FACE':
        raise RuntimeError('Missing V5 per-leaf topology metadata: ' + obj.name)
    leaves = {}
    for face in data.polygons:
        leaf_id = id_attr.data[face.index].value
        group = group_attr.data[face.index].value
        row = leaves.setdefault(leaf_id, {'vertices': set(), 'group': group})
        row['vertices'].update(face.vertices)
    for leaf_id, row in leaves.items():
        vertices = sorted(row['vertices'])
        if len(vertices) != 8 or vertices != list(range(vertices[0], vertices[0] + 8)):
            raise RuntimeError('Expected the preserved closed eight-vertex V5 leaf: %s / %s' % (obj.name, leaf_id))
        row['vertices'] = vertices
    return leaves


def _branch_plan(obj, crown_index, branch_count):
    # Exact construction contract of refine_art_and_structure._make_lobe:
    # leader = 3 rings*9, then each arm = 8 rings*8 + 10 stems*(5 rings*5).
    expected = 27 + branch_count * (64 + 10 * 25)
    if len(obj.data.vertices) != expected or obj.data.shape_keys:
        raise RuntimeError('V5 short-stem topology changed; preserve it instead of guessing: ' + obj.name)
    coordinates = [v.co.copy() for v in obj.data.vertices]
    displacements = []
    for branch in range(branch_count):
        arm_start = 27 + branch * 314
        for shoot in range(10):
            amplitude = _spread(crown_index, branch, shoot)
            stem_start = arm_start + 64 + shoot * 25
            for ring in range(5):
                delta = _stem_shift(ring / 4, amplitude)
                for around in range(5):
                    coordinates[stem_start + ring * 5 + around] += delta
            displacements.append(amplitude)
    return coordinates, {'object': obj.name, 'short_stems': branch_count * 10,
                         'terminal_vertical_shift_range_m': [round(min(displacements), 4), round(max(displacements), 4)],
                         'medium_arms_and_attachment_origins_changed': False}


def _leaf_plan(obj, branch_count=None):
    leaves = _leaf_map(obj)
    keys = obj.data.shape_keys
    if keys is None or keys.key_blocks.get('Basis') is None:
        raise RuntimeError('The source must retain its native V5 leaf Shape Keys: ' + obj.name)
    crown_index = int(obj['v5_crown_index'])
    basis = _vectors(keys.key_blocks['Basis'].data)
    originals = {key.name: _vectors(key.data) for key in keys.key_blocks}
    updated = {name: [co.copy() for co in points] for name, points in originals.items()}
    centre_attr = obj.data.attributes.get('v5_leaf_center')
    base_attr = obj.data.attributes.get('v5_leaf_base')
    if centre_attr is None or base_attr is None:
        raise RuntimeError('Missing local leaf centre/base attributes: ' + obj.name)
    centres = [Vector(item.vector) for item in centre_attr.data]
    bases = [Vector(item.vector) for item in base_attr.data]
    group_start = min(row['group'] for row in leaves.values())
    if crown_index < 0:
        long_scale, wide_scale = 1.88, 2.10
    elif crown_index >= 15:
        long_scale, wide_scale = 2.05, 2.30
    elif crown_index >= 11:
        long_scale, wide_scale = 2.00, 2.25
    else:
        long_scale, wide_scale = 1.92, 2.20
    min_shift, max_shift = 0, 0
    for leaf_id, record in sorted(leaves.items()):
        vertices = record['vertices']
        old = [basis[i] for i in vertices]
        base = bases[vertices[0]].copy()
        group = record['group']
        local_group = group - group_start
        node_rank = (leaf_id % 14) // 2
        t = .22 + node_rank * .115
        if crown_index >= 0:
            branch, shoot = divmod(local_group, 10)
            if branch >= branch_count:
                raise RuntimeError('Leaf group is outside its actual V5 support hierarchy: ' + obj.name)
            delta = _stem_shift(t, _spread(crown_index, branch, shoot))
        else:
            delta = Vector()
        new_base = base + delta
        min_shift, max_shift = min(min_shift, delta.z), max(max_shift, delta.z)
        axis = (old[3] - old[0]).normalized()
        side = (old[1] - old[5]).normalized()
        normal = axis.cross(side).normalized()
        side = normal.cross(axis).normalized()
        old_length = (old[3] - old[0]).length
        old_half_width = (old[1] - old[5]).length / (2 * .86)
        pitch = PITCH[(node_rank + group % 3) % 7] + (.10 if group % 2 else -.10)
        roll = (-.20 if leaf_id % 2 else .20) + .06 * math.sin(group * 1.7)
        rotation = (Quaternion(side, pitch) @ Quaternion(axis, roll)).to_matrix()
        orientation = Matrix((axis, side, normal)).transposed()
        transform = rotation @ orientation @ Matrix.Diagonal((long_scale, wide_scale, 1.55)) @ orientation.transposed()
        folded_normal = rotation @ normal
        new_length, new_width = old_length * long_scale, old_half_width * wide_scale
        fold_vectors = [folded_normal * (new_length * .035 * tt * tt + new_width * .08 * edge)
                        for tt, edge in zip(RIM_T, RIM_SIDE)]
        for key_name, source_coordinates in originals.items():
            if key_name in {'V5_Leaf_Breeze_X', 'V5_Leaf_Breeze_Y'}:
                continue
            destination = updated[key_name]
            for rank, vertex in enumerate(vertices):
                relative = source_coordinates[vertex] - base
                denominator = (basis[vertex] - base).length
                local_scale = relative.length / denominator if denominator > 1e-8 else 0
                destination[vertex] = new_base + transform @ relative + fold_vectors[rank] * local_scale
        new_basis = updated['Basis']
        centre = (new_basis[vertices[6]] + new_basis[vertices[7]]) * .5
        for rank, vertex in enumerate(vertices):
            centres[vertex] = centre.copy()
            bases[vertex] = new_base.copy()
            # Keep coherent native wind axes. Transforming the old breeze
            # offsets with each leaf's pitch would rotate wind in 10k directions.
            flutter = .064 * RIM_T[rank] ** 2 * (.72 + .28 * math.sin(leaf_id * 2.39996323))
            if 'V5_Leaf_Breeze_X' in updated:
                updated['V5_Leaf_Breeze_X'][vertex] = new_basis[vertex] + Vector((flutter, 0, 0))
            if 'V5_Leaf_Breeze_Y' in updated:
                updated['V5_Leaf_Breeze_Y'][vertex] = new_basis[vertex] + Vector((0, flutter, 0))
    old_lo = [min(point[i] for point in basis) for i in range(3)]
    old_hi = [max(point[i] for point in basis) for i in range(3)]
    new_lo = [min(point[i] for point in updated['Basis']) for i in range(3)]
    new_hi = [max(point[i] for point in updated['Basis']) for i in range(3)]
    record = {
        'object': obj.name, 'crown_index': crown_index, 'leaves': len(leaves),
        'length_multiplier': long_scale, 'width_multiplier': wide_scale,
        'midrib_thickness_multiplier': 1.55,
        'leaf_pitch_radians_range': [-.88, .90],
        'attached_base_vertical_shift_range_m': [round(min_shift, 5), round(max_shift, 5)],
        'before_local_bounds': [_round(old_lo), _round(old_hi)],
        'after_local_bounds': [_round(new_lo), _round(new_hi)],
        'ids_groups_roles_topology_preserved': True,
        'native_shape_key_names_preserved': list(originals),
    }
    return updated, centres, bases, record


def _palette(bpy, env):
    colors = {
        'Leaf_Main': ((.150, .390, .235), (.110, .360, .245), (.200, .345, .230), (.100, .280, .235)),
        'Leaf_Light': ((.210, .460, .290), (.180, .430, .290), (.280, .410, .275), (.160, .350, .290)),
        'Leaf_Shade': ((.090, .290, .195), (.075, .270, .200), (.135, .270, .185), (.075, .220, .200)),
    }
    weights = ('(max(0,1-4*s)+max(0,4*s-3))', 'max(0,1-abs(4*s-1))',
               'max(0,1-abs(4*s-2))', 'max(0,1-abs(4*s-3))')
    records = []
    for name, seasons in colors.items():
        material = bpy.data.materials[name]
        node = material.node_tree.nodes.get('V5_Authored_Palette')
        if node is None:
            raise RuntimeError('The actual V5 seasonal palette is missing: ' + name)
        before = list(material.diffuse_color)
        for channel in range(3):
            driver = node.outputs[0].driver_add('default_value', channel).driver
            driver.type = 'SCRIPTED'
            while driver.variables:
                driver.variables.remove(driver.variables[0])
            variable = driver.variables.new()
            variable.name, variable.type = 's', 'SINGLE_PROP'
            variable.targets[0].id = env
            variable.targets[0].data_path = '["season_phase"]'
            driver.expression = '+'.join('%.6f*%s' % (rgb[channel], weight) for rgb, weight in zip(seasons, weights))
        material.diffuse_color = (*seasons[1], 1)
        node.label = 'V5 full canopy · jade body / warm young tops / native seasons'
        records.append({'material': name, 'before_viewport_rgba': before,
                        'season_linear_rgb': [list(value) for value in seasons],
                        'actual_shader_driver_updated': True, 'downstream_frost_unchanged': True})
    return records


def apply(bpy, root=None):
    scene = bpy.context.scene
    if scene.get('V5_Canopy_Fullness') == VERSION:
        return {'version': VERSION, 'status': 'already_applied', 'master_saved_by_module': False}
    root = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    art = json.loads((root / 'reports/v5/art_structure_v5.json').read_text(encoding='utf-8'))
    branch_counts = {int(row['index']): int(row['medium_branches']) for row in art['lobes']}
    foliage = sorted((obj for obj in scene.objects if obj.type == 'MESH' and
                      (obj.name.startswith('V5_CrownLeaves_') or obj.name == 'V5_TerminalLeaves')),
                     key=lambda obj: obj.name)
    if len(foliage) != 19:
        raise RuntimeError('Expected the 18 authored V5 leaf lobes and their terminal-leaf mesh.')
    leaves_before = sum(int(obj['v5_leaf_count']) for obj in foliage)
    before_objects = len(scene.objects)
    branch_plans, leaf_plans = [], []
    # Prepare all coordinate changes first. A source contract mismatch cannot
    # leave half the crown transformed in the caller's loaded scene.
    for obj in foliage:
        index = int(obj['v5_crown_index'])
        count = branch_counts[index] if index >= 0 else None
        if index >= 0:
            branch_obj = bpy.data.objects['V5_CrownBranches_%02d' % index]
            coordinates, record = _branch_plan(branch_obj, index, count)
            branch_plans.append((branch_obj, coordinates, record))
        updated, centres, bases, record = _leaf_plan(obj, count)
        leaf_plans.append((obj, updated, centres, bases, record))
    for obj, coordinates, record in branch_plans:
        _write_vectors(obj.data.vertices, coordinates)
        obj.data.update()
        obj['v5_fullness_short_stems'] = 'Same rooted short stems, opened vertically; medium arms and origins preserved.'
    for obj, updated, centres, bases, record in leaf_plans:
        for name, coordinates in updated.items():
            _write_vectors(obj.data.shape_keys.key_blocks[name].data, coordinates)
        _write_vectors(obj.data.vertices, updated['Basis'])
        _write_vectors(obj.data.attributes['v5_leaf_center'].data, centres, 'vector')
        _write_vectors(obj.data.attributes['v5_leaf_base'].data, bases, 'vector')
        obj.data.update()
        obj['v5_fullness'] = VERSION
        obj['v5_leaf_center_space'] = 'Basis leaf midrib centre in local mesh coordinates; identical for all eight vertices of each stable leaf.'
        obj['v5_leaf_thickness_m'] = 'Original closed blade midrib thickness multiplied by 1.55; broad folded sides, no added shells.'
    material_changes = _palette(bpy, bpy.data.objects['ENV_Control'])
    scene['V5_Canopy_Fullness'] = VERSION
    scene['V5_Canopy_Fullness_Note'] = '由實際V5渲染修正薄片冠層；既有葉片擴寬折疊、短梢與葉基同步豎向展開，保留全部葉ID與四季風雪控制。'
    bpy.context.view_layer.update()
    return {
        'version': VERSION, 'status': 'applied',
        'module_source': 'scripts/v5/refine_canopy_fullness.py',
        'observed_image': 'previews_v5/00_Production_Hero.png (first V5 working-stage render)',
        'observed_problem': 'Thin horizontal fans and isolated top pads left excessive primary wood exposed; the wide crown lacked continuous volumetric layering.',
        'method': 'Broaden and fold the same solid leaves, fan their rooted short stems vertically, raise middle foliage and lower top fringes into a continuous layered silhouette.',
        'leaf_count_before': leaves_before, 'leaf_count_after': sum(int(obj['v5_leaf_count']) for obj in foliage),
        'objects_before': before_objects, 'objects_after': len(scene.objects),
        'new_objects': 0, 'new_leaves': 0, 'new_core_shells_or_spheres': 0,
        'leaf_triangle_count_unchanged': leaves_before * 12,
        'leaf_records': [record for obj, updated, centres, bases, record in leaf_plans],
        'short_stem_records': [record for obj, coordinates, record in branch_plans],
        'material_changes': material_changes,
        'preserved': ['All FACE leaf IDs, groups and role attributes',
                      'All leaf topology, material indices and wind parents',
                      'Native seasonal and breeze Shape Key names/drivers; winter frost output network',
                      'Main trunk, primary branches, house, shared openings, complete interior, navigation and weather'],
        'attachment_method': 'Leaf-base displacements use the same five-ring piecewise-linear vertical displacement as their actual short-stem mesh; no foliage is moved off its stem.',
        'lod_metadata': 'v5_leaf_center and v5_leaf_base were recomputed in native local coordinates for every vertex; ID/group/role remain unchanged.',
        'evidence_level': 'Authorised original warm-comic design extension; not film-certified botanical anatomy.',
        'master_saved_by_module': False, 'rendered_by_module': False,
    }
