"""V5: a quieter, genuinely lighter, fully three-dimensional illustrated crown.

Call ``apply(bpy, package_root)`` on the recovered V4 scene.  This module does
not open, save, render or export a .blend file.  The caller owns those steps.

The unified main wood and all architecture/interior geometry are preserved.
V4's 3,584 separate shoots and their dense branch meshes are replaced with 18
authored crown lobes.  Every leaf is a closed 8-vertex / 12-triangle solid.
Leaf IDs, groups and local centres are explicit attributes for downstream LOD.
No opaque core spheres, image planes, random spherical scatter, handlers or
custom driver namespace are used.  The existing ENV_Control remains the only
environment controller; wind, local seasonal leaf size and frost stay native.

This is an authorised project design extension, not a claim about the film's
official botanical structure.  Blender Studio references below concern art
methods only; they are not Mole film-reference evidence or imported assets.
"""

from array import array
from pathlib import Path
import json
import math
import random

from mathutils import Vector
from mathutils.bvhtree import BVHTree


VERSION = "V5_Art_Structure_2026_12_01_A"
SEED = 2026120105
OLD_PREFIXES = (
    "V4_LeafShoot_", "V4_BranchHierarchy_", "V4_Crown_Bough_",
    "V4_Primary_Tip_Fork_",
)
METHOD_REFERENCES = [
    {
        "url": "https://studio.blender.org/blog/sprite-fright-the-illusion-of-simplicity/",
        "purpose": "Primary/secondary forms and deliberately limited detail; production method only.",
    },
    {
        "url": "https://studio.blender.org/blog/chunkification-creating-a-design-language-for-sprite-fright/",
        "purpose": "Coherent, simplified shape language; production method only.",
    },
]


def _v(value):
    return Vector(value)


def _rounded(value):
    return [round(float(x), 6) for x in value]


def _driver(owner, prop, expression, env, variables, index=None):
    curve = owner.driver_add(prop) if index is None else owner.driver_add(prop, index)
    drv = curve.driver
    drv.type = 'SCRIPTED'
    while drv.variables:
        drv.variables.remove(drv.variables[0])
    for name, key in variables.items():
        var = drv.variables.new()
        var.name = name
        var.type = 'SINGLE_PROP'
        var.targets[0].id = env
        var.targets[0].data_path = '["%s"]' % key
    drv.expression = expression
    return curve


def _tube(vs, fs, mids, points, radii, material=0, sides=8):
    """Closed tapered tube with a transported frame, avoiding ring flips."""
    points = [_v(p) for p in points]
    off = len(vs)
    previous_u = None
    for i, point in enumerate(points):
        axis = points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]
        if axis.length < 1e-8:
            axis = _v((0, 0, 1))
        axis.normalize()
        if previous_u is None:
            u = axis.cross(_v((0, 0, 1)) if abs(axis.z) < .94 else _v((1, 0, 0)))
        else:
            u = previous_u - axis * previous_u.dot(axis)
            if u.length < .01:
                u = axis.cross(_v((0, 1, 0)))
        u.normalize()
        v = axis.cross(u).normalized()
        previous_u = u
        for j in range(sides):
            a = j * math.tau / sides
            vs.append(tuple(point + radii[i] * (u * math.cos(a) + v * math.sin(a))))
    for i in range(len(points) - 1):
        for j in range(sides):
            a = off + i * sides + j
            b = off + i * sides + (j + 1) % sides
            fs.append((a, b, b + sides, a + sides))
            mids.append(material)
    fs.append(tuple(off + j for j in reversed(range(sides))))
    fs.append(tuple(off + (len(points) - 1) * sides + j for j in range(sides)))
    mids.extend((material, material))


def _bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return p0 * u ** 3 + p1 * (3 * u * u * t) + p2 * (3 * u * t * t) + p3 * t ** 3


def _curve(p0, p1, p2, p3, steps=7):
    return [_bezier(p0, p1, p2, p3, i / steps) for i in range(steps + 1)]


def _mesh(bpy, name, vertices, faces, collection, materials, indices=None, parent=None):
    data = bpy.data.meshes.new(name + "_Mesh")
    data.from_pydata(vertices, [], faces)
    data.update()
    for mat in materials:
        data.materials.append(mat)
    for i, polygon in enumerate(data.polygons):
        polygon.use_smooth = True
        if indices is not None:
            polygon.material_index = indices[i]
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.parent = parent
    obj["made_for_project"] = "SkyTree V5; original authored procedural geometry"
    obj["v5_generated"] = True
    return obj


def _empty(bpy, name, collection, parent=None):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.parent = parent
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = .32
    obj["v5_generated"] = True
    return obj


def _wood_bvh(bpy, obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    try:
        return BVHTree.FromPolygons(
            [evaluated.matrix_world @ p.co for p in data.vertices],
            [tuple(p.vertices) for p in data.polygons], epsilon=.0001,
        )
    finally:
        evaluated.to_mesh_clear()


def _season_expression(colors, channel):
    weights = (
        '(max(0,1-4*s)+max(0,4*s-3))',
        'max(0,1-abs(4*s-1))',
        'max(0,1-abs(4*s-2))',
        'max(0,1-abs(4*s-3))',
    )
    return '+'.join('%.6f*%s' % (c[channel], w) for c, w in zip(colors, weights))


def _primary_bsdf(material):
    if not material or not material.use_nodes:
        return None
    tree = material.node_tree
    main = tree.nodes.get('Principled BSDF')
    if main and main.type == 'BSDF_PRINCIPLED':
        return main
    return next((n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED'
                 and 'frost' not in (n.name + n.label).lower()), None)


def _set_palette(material, env, colors, roughness=None):
    """Drive the actual base-colour input; preserve the downstream frost mix."""
    bsdf = _primary_bsdf(material)
    if bsdf is None:
        return None
    nt = material.node_tree
    before = list(material.diffuse_color)
    node = nt.nodes.get('V5_Authored_Palette')
    if node is None:
        node = nt.nodes.new('ShaderNodeRGB')
        node.name = 'V5_Authored_Palette'
    node.label = 'V5 large colour families / native ENV seasons'
    node.location = (bsdf.location.x - 230, bsdf.location.y + 130)
    palette = colors if len(colors) == 4 and isinstance(colors[0], (list, tuple)) else None
    base = palette[1] if palette else colors
    node.outputs[0].default_value = (*base, 1)
    for link in list(bsdf.inputs['Base Color'].links):
        nt.links.remove(link)
    nt.links.new(node.outputs[0], bsdf.inputs['Base Color'])
    if palette:
        for channel in range(3):
            _driver(node.outputs[0], 'default_value', _season_expression(palette, channel),
                    env, {'s': 'season_phase'}, channel)
    material.diffuse_color = (*base, 1)
    if roughness is not None and not bsdf.inputs['Roughness'].is_linked:
        # Wetness-driven grass/soil roughness is intentionally not passed here.
        bsdf.inputs['Roughness'].default_value = roughness
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = .22
    # Retain useful normal structure at a restrained scale. Colour noise is
    # bypassed by the explicit palette, rather than multiplied into the leaves.
    for node2 in nt.nodes:
        if node2.type == 'BUMP':
            node2.inputs['Strength'].default_value = min(float(node2.inputs['Strength'].default_value), .075)
            node2.inputs['Distance'].default_value = min(float(node2.inputs['Distance'].default_value), .008)
        if node2.type == 'TEX_NOISE':
            node2.inputs['Detail'].default_value = min(float(node2.inputs['Detail'].default_value), 1)
            node2.inputs['Roughness'].default_value = .38
    return {
        'material': material.name,
        'previous_viewport_rgba': before,
        'summer_or_constant_linear_rgb': list(base),
        'seasonal_palette': [list(c) for c in palette] if palette else None,
        'actual_shader_input_reconnected': True,
        'frost_output_network_preserved': bool(nt.nodes.get('V4_Canopy_Frost_Mix')),
    }


def _materials(bpy, env):
    # Four cyclic anchors: spring, summer, autumn, winter. Autumn keeps the
    # blue-green identity; it is a restrained warm shift rather than red maple.
    palettes = {
        'Leaf_Main': ((.105, .325, .230), (.075, .290, .245), (.145, .280, .210), (.075, .235, .242)),
        'Leaf_Light': ((.145, .395, .270), (.115, .365, .305), (.205, .345, .252), (.115, .305, .305)),
        'Leaf_Shade': ((.070, .255, .195), (.052, .225, .205), (.092, .230, .190), (.055, .195, .213)),
        'Ground_Grass': ((.245, .390, .150), (.205, .345, .137), (.290, .325, .145), (.185, .270, .195)),
        'Grass_Blade': ((.215, .385, .140), (.170, .330, .125), (.265, .325, .145), (.155, .255, .175)),
        'Grass_Tip': ((.300, .440, .205), (.255, .395, .180), (.355, .385, .200), (.225, .320, .225)),
    }
    constants = {
        'Bark_Main': ((.340, .220, .125), .84),
        'Bark_Ridge': ((.395, .275, .170), .84),
        'Bark_Dark': ((.235, .145, .085), .86),
        'Wood_Warm': ((.445, .300, .172), .76),
        'Wood_Light': ((.610, .445, .280), .76),
        'Wood_Edge': ((.295, .185, .105), .80),
        'Roof_Teal': ((.105, .280, .295), .75),
        'Roof_Terracotta': ((.405, .205, .155), .80),
        'Roof_Accent': ((.510, .280, .210), .77),
        'Wall_Cream': ((.740, .640, .455), .84),
        'Door_Blue': ((.060, .280, .355), .67),
    }
    records = []
    for name, colors in palettes.items():
        material = bpy.data.materials.get(name)
        item = _set_palette(material, env, colors, .80 if name.startswith('Leaf_') else None)
        if item:
            records.append(item)
    for name, (color, roughness) in constants.items():
        item = _set_palette(bpy.data.materials.get(name), env, color, roughness)
        if item:
            records.append(item)
    wood = bpy.data.materials.get('V5_Crown_Wood') or bpy.data.materials.new('V5_Crown_Wood')
    wood.use_nodes = True
    item = _set_palette(wood, env, (.345, .235, .145), .85)
    records.append(item)
    wood['v5_semantics'] = 'Quiet honey-coloured crown structure; no high-frequency dark branch texture.'
    return [bpy.data.materials[n] for n in ('Leaf_Main', 'Leaf_Light', 'Leaf_Shade')], wood, records


class LeafBatch:
    """A lobe's editable leaves, with an explicit per-leaf LOD contract."""
    def __init__(self):
        self.verts, self.faces, self.materials = [], [], []
        self.ids, self.groups, self.roles = [], [], []
        self.centres, self.bases = [], []
        self.autumn, self.winter, self.breeze_x, self.breeze_y = [], [], [], []
        self.count = 0

    def add(self, base, direction, normal, length, half_width, material, leaf_id, group, role):
        base, direction, normal = _v(base), _v(direction), _v(normal)
        direction.normalize()
        side = normal.cross(direction)
        if side.length < .05:
            side = _v((0, 1, 0)).cross(direction)
        side.normalize()
        normal = direction.cross(side).normalized()
        # The rim is coplanar; opposed raised/lowered midribs make a closed,
        # nonzero-volume blade without thin double-sided planes or side slivers.
        outline = ((0, 0), (.30, .86), (.72, .73), (1, 0), (.72, -.73), (.30, -.86))
        points = [base + direction * (t * length) + side * (w * half_width) for t, w in outline]
        thickness = min(.047, max(.026, length * .031))
        centre = base + direction * (length * .51)
        points.extend((centre + normal * thickness * .67, centre - normal * thickness * .33))
        off = len(self.verts)
        selected_autumn = leaf_id % 7 == 0
        selected_winter = leaf_id % 9 == 0
        for point in points:
            self.verts.append(tuple(point))
            self.centres.append(tuple(centre))
            self.bases.append(tuple(base))
            self.autumn.append(tuple(base + (point - base) * (.63 if selected_autumn else 1)))
            self.winter.append(tuple(base + (point - base) * (.78 if selected_winter else 1)))
            t = max(0, min(1, (point - base).dot(direction) / length))
            flutter = .038 * t * t * (.72 + .28 * math.sin(leaf_id * 2.39996323))
            self.breeze_x.append(tuple(point + _v((flutter, 0, 0))))
            self.breeze_y.append(tuple(point + _v((0, flutter, 0))))
        for i in range(6):
            j = (i + 1) % 6
            self.faces.extend(((off + i, off + 6, off + j), (off + i, off + j, off + 7)))
            self.materials.extend((material, material))
            self.ids.extend((leaf_id, leaf_id))
            self.groups.extend((group, group))
            self.roles.extend((role, role))
        self.count += 1

    def object(self, bpy, name, collection, materials, env, crown_index, parent=None):
        ob = _mesh(bpy, name, self.verts, self.faces, collection, materials, self.materials, parent)
        ob['v5_leaf_count'] = self.count
        ob['solid_leaves'] = self.count
        ob['v5_crown_index'] = crown_index
        ob['v5_semantics'] = 'Closed 3D leaves; 8 vertices and 12 triangles per stable leaf ID; no wood faces.'
        ob['v5_lod_attribute_space'] = 'POINT centres/bases are local to this object; FACE IDs remain stable across seasons.'
        ob['v5_leaf_thickness_m'] = '0.026–0.047 at midrib, tapering to the physical blade edge'
        ob['v5_unique_leaf_ids'] = len(set(self.ids))
        for name2, values in (('v5_leaf_id', self.ids), ('v5_leaf_group', self.groups), ('v5_leaf_role', self.roles)):
            attr = ob.data.attributes.new(name2, 'INT', 'FACE')
            attr.data.foreach_set('value', values)
        for name2, values in (('v5_leaf_center', self.centres), ('v5_leaf_base', self.bases)):
            attr = ob.data.attributes.new(name2, 'FLOAT_VECTOR', 'POINT')
            attr.data.foreach_set('vector', array('f', (v for xyz in values for v in xyz)))
        ob.shape_key_add(name='Basis', from_mix=False)
        for name2, coordinates, expression, variables in (
            ('V5_Autumn_Local_Leaf_Size', self.autumn, 'max(0,1-abs(4*s-2))', {'s': 'season_phase'}),
            ('V5_Winter_Local_Leaf_Size', self.winter, 'max(0,1-abs(4*s-3))', {'s': 'season_phase'}),
            ('V5_Leaf_Breeze_X', self.breeze_x, 'min(2,max(0,w))*sin(frame*.019+.77)*cos(d*.01745329252)', {'w': 'wind_strength', 'd': 'wind_direction'}),
            ('V5_Leaf_Breeze_Y', self.breeze_y, 'min(2,max(0,w))*sin(frame*.019+.77)*sin(d*.01745329252)', {'w': 'wind_strength', 'd': 'wind_direction'}),
        ):
            key = ob.shape_key_add(name=name2, from_mix=False)
            key.data.foreach_set('co', array('f', (v for xyz in coordinates for v in xyz)))
            if 'Breeze' in name2:
                key.slider_min, key.slider_max = -2, 2
            _driver(key, 'value', expression, env, variables)
        return ob


def _source_endpoints():
    values = []
    for i in range(11):
        a = math.tau * i / 11 + .16
        z = 10.5 + (i % 3) * 1.3
        reach = 12.8 + (i % 4) * 1.2
        p2 = _v((8.4 * math.cos(a - .05), 8.4 * math.sin(a - .05), z + 6.8))
        end = _v((reach * math.cos(a), reach * math.sin(a), 23 + (i % 3) * 1.2))
        values.append((i, end, (end - p2).normalized()))
    return values


def _domains():
    """Authored large/medium/small arrangement; no equal-size spherical scatter."""
    result = []
    radii = (11.4, 11.6, 11.0, 13.0, 11.6, 12.0, 13.1, 13.3, 11.1, 11.6, 12.1)
    large = {0, 3, 6, 8}
    for i, radius in enumerate(radii):
        a = math.tau * i / 11 + .16
        radial = _v((math.cos(a), math.sin(a), 0))
        centre = radial * radius + _v((0, 0, 21.7 + .55 * (i % 3) + .22 * math.sin(i * 1.6)))
        extent = (5.45, 4.55, 3.25) if i in large else (4.65, 4.05, 2.95)
        result.append((centre, _v(extent), 5 if i in large else 4, 'lower_large' if i in large else 'lower_medium'))
    for i, degrees in enumerate((24, 120, 208, 302)):
        a = math.radians(degrees)
        radius = (7.1, 6.8, 7.5, 6.6)[i]
        centre = _v((radius * math.cos(a), radius * math.sin(a), (26.4, 26.8, 26.1, 26.9)[i]))
        result.append((centre, _v((5.8, 5.1, 3.25)), 4, 'middle_large'))
    for centre, extent in (
        ((-2.8, 1.6, 30.0), (4.2, 3.8, 2.7)),
        ((3.5, 1.7, 29.6), (3.9, 3.6, 2.6)),
        ((0, -3.0, 30.4), (4.0, 3.9, 2.6)),
    ):
        result.append((_v(centre), _v(extent), 3, 'top_small'))
    return result


def _leaf_spray(batch, curve, rng, leaf_id, group, normal_bias, material, length_factor=1, role=1):
    """Seven pairs grow from their actual stem, with a broad illustrated rhythm."""
    p0, p1, p2, p3 = curve
    for j in range(7):
        t = .22 + j * .115
        node = _bezier(p0, p1, p2, p3, t)
        direction = (_bezier(p0, p1, p2, p3, min(1, t + .015)) - node).normalized()
        side = _v((0, 0, 1)).cross(direction)
        if side.length < .1:
            side = _v((0, 1, 0))
        side.normalize()
        for sign in (-1, 1):
            normal = (_v((0, 0, .9)) + normal_bias * .25 + _v((rng.uniform(-.12, .12), rng.uniform(-.12, .12), 0))).normalized()
            axis = (direction * .36 + side * sign * .87 + _v((0, 0, rng.uniform(-.08, .18)))).normalized()
            length = (1.19 - .17 * t) * length_factor * rng.uniform(.93, 1.07)
            width = length * rng.uniform(.34, .41)
            batch.add(node, axis, normal, length, width, material, leaf_id, group, role)
            leaf_id += 1
    return leaf_id


def _make_lobe(bpy, index, domain, guide, assembly, wood_bvh, foliage_col, structure_col, materials, wood, env, leaf_id, group_id):
    centre, extent, branch_count, role = domain
    radial = _v((centre.x, centre.y, 0))
    if radial.length < 1:
        radial = _v((math.cos(index), math.sin(index), 0))
    radial.normalize()
    tangent = _v((-radial.y, radial.x, 0))
    growth = centre - radial * 1.35 - _v((0, 0, .8))
    hit, normal, _, distance = wood_bvh.find_nearest(growth - radial * .5)
    if hit is None:
        raise RuntimeError('No main-wood surface for V5 lobe %02d.' % index)
    start = hit - normal * .25
    radius = min(.29, max(.19, distance * .045))
    vs, fs, mi = [], [], []
    mid = start.lerp(growth, .50) + _v((0, 0, .28))
    _tube(vs, fs, mi, [start, start.lerp(mid, .6), mid, growth + (growth - mid).normalized() * .025],
          [radius, radius * .87, radius * .65, .115], sides=10)
    support = _mesh(bpy, 'V5_CrownSupport_%02d' % index, vs, fs, structure_col, [wood], mi, assembly)
    support['v5_semantics'] = 'One quiet static support; embedded root, tapered end at wind pivot.'
    support['v5_crown_index'] = index

    guide.name = 'V5_CrownWind_%02d' % index
    guide.parent = assembly
    guide.location = growth
    guide.scale = (1, 1, 1)
    if guide.animation_data:
        for driver in list(guide.animation_data.drivers):
            if driver.data_path == 'scale':
                guide.driver_remove('scale', driver.array_index)
    guide['v5_semantics'] = 'Existing native ENV wind axis reused at a supported branch junction.'
    guide['v5_crown_index'] = index
    guide['v5_generated'] = True

    local_centre = centre - growth
    rng = random.Random(SEED + index * 157)
    wood_vs, wood_fs, wood_mi = [], [], []
    leader = [Vector(), local_centre * .48, local_centre + radial * .5 + _v((0, 0, .5))]
    _tube(wood_vs, wood_fs, wood_mi, leader, [.12, .105, .045], sides=9)
    batch = LeafBatch()
    # Deliberately unequal fan directions. No complete radial wire cage.
    directions = (
        (.75, -.68, -.18), (.90, .43, .20), (-.18, .86, .38),
        (-.58, -.50, .02), (.12, -.12, .94),
    )
    if branch_count == 3:
        directions = ((.78, -.58, -.12), (.55, .68, .34), (-.65, .06, .65))
    first_leaf = leaf_id
    for branch_index in range(branch_count):
        rr, tt, zz = directions[branch_index]
        if index % 2:
            tt = -tt
        endpoint = local_centre + radial * (rr * extent.x * .70) + tangent * (tt * extent.y * .72) + _v((0, 0, zz * extent.z * .78))
        node = leader[0].lerp(leader[-1], .18 + .57 * branch_index / max(1, branch_count - 1))
        c1 = node.lerp(endpoint, .32) + _v((0, 0, .24))
        c2 = node.lerp(endpoint, .73) + _v((0, 0, .17))
        points = _curve(node, c1, c2, endpoint, 7)
        _tube(wood_vs, wood_fs, wood_mi, points, [.108 * (1 - i / 7) ** 1.12 + .013 for i in range(8)], sides=8)
        for shoot in range(10):
            t = .28 + shoot * .063
            origin = _bezier(node, c1, c2, endpoint, t)
            forward = (_bezier(node, c1, c2, endpoint, min(1, t + .03)) - origin).normalized()
            across = _v((0, 0, 1)).cross(forward)
            if across.length < .1:
                across = tangent.copy()
            across.normalize()
            sign = -1 if shoot % 2 else 1
            direction = (forward * .51 + across * sign * .78 + _v((0, 0, (-.28, .16, .45, -.10, .27)[shoot % 5]))).normalized()
            length = rng.uniform(1.30, 1.73) * (1.04 if role == 'lower_large' else .96)
            end = origin + direction * length
            q1 = origin.lerp(end, .34) + _v((0, 0, .10))
            q2 = origin.lerp(end, .74) + _v((0, 0, .08))
            stem = _curve(origin, q1, q2, end, 4)
            _tube(wood_vs, wood_fs, wood_mi, stem, [.026, .022, .016, .010, .004], sides=5)
            # Large coherent hue patches: whole sprays share one leaf family.
            world_z = growth.z + end.z
            color = 1 if world_z > centre.z + .8 else (2 if world_z < centre.z - .7 else 0)
            leaf_role = 2 if t > .70 else (0 if t < .45 else 1)
            leaf_id = _leaf_spray(batch, (origin, q1, q2, end), rng, leaf_id, group_id, radial, color,
                                 1.07 if role == 'lower_large' else 1.0, leaf_role)
            group_id += 1
    branches = _mesh(bpy, 'V5_CrownBranches_%02d' % index, wood_vs, wood_fs, foliage_col, [wood], wood_mi, guide)
    branches['v5_crown_index'] = index
    branches['v5_semantics'] = '1 leader > %d deliberate medium branches > %d leaf-bearing short stems; no extra twig web.' % (branch_count, branch_count * 10)
    leaves = batch.object(bpy, 'V5_CrownLeaves_%02d' % index, foliage_col, materials, env, index, guide)
    return leaf_id, group_id, {
        'index': index, 'role': role, 'centre_m': _rounded(centre),
        'design_extent_m': _rounded(extent), 'wind_origin_m': _rounded(growth),
        'embedded_support_root_m': _rounded(start), 'support_root_radius_m': round(radius, 5),
        'medium_branches': branch_count, 'short_stems': branch_count * 10,
        'leaves': batch.count, 'leaf_id_range': [first_leaf, leaf_id - 1],
        'objects': [support.name, guide.name, branches.name, leaves.name],
    }


def _tip_records(package_root):
    path = package_root / 'reports' / 'v4' / 'branch_tips_refinement_v4.json'
    report = json.loads(path.read_text(encoding='utf-8'))
    records = report['extensions']
    if len(records) != 11:
        raise RuntimeError('V5 requires the 11 measured V4 main-wood terminal records.')
    return records


def _terminal_forks(bpy, records, structure_col, foliage_col, assembly, materials, wood, env, leaf_id, group_id):
    batch, rows = LeafBatch(), []
    for (index, source_end, axis), record in zip(_source_endpoints(), records):
        cap = _v(record['actual_terminal_surface_m'])
        anchor = _v(record['embedded_start_m'])
        cap_radius = max(.285, float(record['continuation_cap_radius_m']))
        base_radius = float(record['embedded_first_ring_radius_m'])
        sideways = axis.cross(_v((0, 0, 1)))
        if sideways.length < .1:
            sideways = _v((1, 0, 0))
        sideways.normalize()
        split = cap + axis * .48
        vs, fs, mi = [], [], []
        _tube(vs, fs, mi, [anchor, cap - axis * .22, cap, split], [base_radius, cap_radius, cap_radius, .205], sides=12)
        rng = random.Random(SEED + 10000 + index)
        ends = []
        for fork in range(2):
            sign = -1 if fork else 1
            direction = (axis * .78 + sideways * sign * (.29 if fork == 0 else .37) + _v((0, 0, .10))).normalized()
            end = split + direction * (1.14 if fork == 0 else .94)
            q1 = split + axis * .32
            q2 = split.lerp(end, .76) + _v((0, 0, .07))
            curve = _curve(split, q1, q2, end, 7)
            r0 = .19 if fork == 0 else .12
            _tube(vs, fs, mi, curve, [r0 * (1 - k / 7) ** 1.2 + .004 for k in range(8)], sides=8)
            leaf_id = _leaf_spray(batch, (split, q1, q2, end), rng, leaf_id, group_id,
                                 _v((cap.x, cap.y, 0)).normalized(), 0, .91, 2)
            group_id += 1
            ends.append(_rounded(end))
        obj = _mesh(bpy, 'V5_PrimaryTip_%02d' % index, vs, fs, structure_col, [wood], mi, assembly)
        obj['v5_semantics'] = 'Short forward tapered paired fork with real attached leaves; cap contained inside wood.'
        obj['source_primary'] = 'Branch_Primary_%02d inside SkyTree_MainTrunk_Hollow' % index
        rows.append({
            'object': obj.name, 'source_endpoint_m': _rounded(source_end), 'actual_cap_m': _rounded(cap),
            'embedded_start_m': _rounded(anchor), 'cap_plane_radius_m': cap_radius,
            'endpoints_m': ends, 'attached_leaves': 28,
            'intentional_contact': 'Old .26m cap is inside the continuation; fork roots deliberately share the same wood junction.',
        })
    terminal_leaves = batch.object(bpy, 'V5_TerminalLeaves', foliage_col, materials, env, -1, assembly)
    terminal_leaves['v5_semantics'] = '308 solid leaves on 22 short primary-terminal forks; per-leaf native breeze keeps bases fixed.'
    return leaf_id, group_id, rows


def apply(bpy, root=None):
    """Replace only the V4 fine crown and adjust actual editable shader colours.

    ``root`` is the package directory, not a Blender object. No file is saved.
    Return values are production counts and scope records from this construction,
    not a global collision, performance or visual-acceptance claim.
    """
    scene = bpy.context.scene
    if scene.get('V5_Art_Structure_Version') == VERSION:
        return {'version': VERSION, 'status': 'already_applied', 'master_saved_by_module': False}
    package_root = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    records = _tip_records(package_root)
    env = bpy.data.objects.get('ENV_Control')
    main_wood = bpy.data.objects.get('SkyTree_MainTrunk_Hollow')
    foliage_col = bpy.data.collections.get('TREE_FOLIAGE')
    structure_col = bpy.data.collections.get('TREE_STRUCTURE')
    if not all((env, main_wood, foliage_col, structure_col)):
        raise RuntimeError('Apply V5 to the restored complete V4 scene with its ENV_Control and main collections.')
    guides = sorted((o for o in foliage_col.objects if o.type == 'EMPTY' and o.name.startswith('FoliagePivot_')), key=lambda o: o.name)
    if len(guides) < 18:
        raise RuntimeError('The V4 source must contain at least 18 existing native foliage wind guides.')
    for name in ('Leaf_Main', 'Leaf_Light', 'Leaf_Shade'):
        if not bpy.data.materials.get(name):
            raise RuntimeError('Missing source leaf material: ' + name)

    old_frame, old_subframe = scene.frame_current, scene.frame_subframe
    scene.frame_set(1)
    bpy.context.view_layer.update()
    before_objects = len(scene.objects)
    old_objects = [o for o in list(scene.objects) if o.name.startswith(OLD_PREFIXES)]
    old_leaves = sum(int(o.get('solid_leaves', 18)) for o in old_objects if o.name.startswith('V4_LeafShoot_'))
    removed_names = [o.name for o in old_objects]
    removed_by_prefix = {prefix: sum(o.name.startswith(prefix) for o in old_objects) for prefix in OLD_PREFIXES}
    old_meshes = {o.data for o in old_objects if o.type == 'MESH'}
    old_polygons = sum(len(o.data.polygons) for o in old_objects if o.type == 'MESH')
    old_shape_fingerprint = {
        'object': main_wood.name, 'vertices': len(main_wood.data.vertices), 'polygons': len(main_wood.data.polygons),
    }
    # Source topology is read for support placement only. No global remesh or
    # Boolean can alter the already-correct room, entrance or window interfaces.
    wood_bvh = _wood_bvh(bpy, main_wood)
    for obj in old_objects:
        bpy.data.objects.remove(obj, do_unlink=True)
    removed_mesh_data = []
    for data in old_meshes:
        if data.users == 0:
            removed_mesh_data.append(data.name)
            bpy.data.meshes.remove(data)
    unused_guides_removed = []
    for guide in guides[18:]:
        if not guide.children:
            unused_guides_removed.append(guide.name)
            bpy.data.objects.remove(guide, do_unlink=True)

    materials, wood, material_changes = _materials(bpy, env)
    assembly = _empty(bpy, 'V5_Canopy_Assembly', foliage_col)
    assembly['v5_semantics'] = '18 authored lobes; large/medium/small shapes and continuous physical wood/leaf connections.'
    leaf_id, group_id = 0, 0
    lobes = []
    for index, domain in enumerate(_domains()):
        leaf_id, group_id, row = _make_lobe(bpy, index, domain, guides[index], assembly, wood_bvh,
                                           foliage_col, structure_col, materials, wood, env, leaf_id, group_id)
        lobes.append(row)
    leaf_id, group_id, terminals = _terminal_forks(bpy, records, structure_col, foliage_col, assembly,
                                                 materials, wood, env, leaf_id, group_id)
    scene['V5_Art_Structure_Version'] = VERSION
    scene['V5_Canopy_Leaf_Count'] = leaf_id
    scene['V5_Design_Note'] = '原創溫暖漫畫風擴充；18 個主冠瓣，真正刪減枝葉，不變更主幹、門窗或室內幾何。'
    bpy.context.view_layer.update()
    generated = [o for o in scene.objects if o.get('v5_generated')]
    mesh_objects = [o for o in generated if o.type == 'MESH']
    report = {
        'version': VERSION, 'status': 'applied', 'evidence_level': 'authorised project design extension',
        'module_source': 'scripts/v5/refine_art_and_structure.py',
        'method_references': METHOD_REFERENCES,
        'before': {
            'scene_objects': before_objects, 'old_crown_objects': len(old_objects),
            'solid_leaves': old_leaves, 'old_crown_instance_polygons': old_polygons,
            'main_wood': old_shape_fingerprint,
        },
        'removed': {
            'objects_by_prefix': removed_by_prefix, 'object_names': removed_names,
            'unused_wind_guides': unused_guides_removed, 'unreferenced_mesh_data': removed_mesh_data,
        },
        'after': {
            'scene_objects': len(scene.objects), 'v5_crown_objects_including_guides': len(generated),
            'crown_mesh_objects': len(mesh_objects), 'wind_guides': 18,
            'crown_lobes': 18, 'lobe_layers': {'lower': 11, 'middle': 4, 'top': 3},
            'solid_leaves': leaf_id, 'leaf_groups': group_id,
            'leaf_vertices_each': 8, 'leaf_triangles_each': 12,
            'leaf_triangle_total': leaf_id * 12,
            'controlled_medium_branches': sum(l['medium_branches'] for l in lobes),
            'short_leaf_bearing_stems': sum(l['short_stems'] for l in lobes) + 22,
            'crown_mesh_polygons': sum(len(o.data.polygons) for o in mesh_objects),
            'source_leaf_reduction_percent': round(100 * (1 - leaf_id / old_leaves), 3) if old_leaves else None,
        },
        'lod_contract': {
            'v5_leaf_id': 'FACE INT; a globally stable ID shared by all 12 triangles of one complete leaf.',
            'v5_leaf_group': 'FACE INT; stable leaf-bearing short-stem group, 14 leaves per group.',
            'v5_leaf_role': 'FACE INT; 0 inner fill, 1 middle, 2 silhouette/terminal priority.',
            'v5_leaf_center': 'POINT FLOAT_VECTOR; one local-space centre repeated on all 8 leaf vertices.',
            'v5_leaf_base': 'POINT FLOAT_VECTOR; attached base for contact-preserving local scaling.',
            'object_properties': ['v5_leaf_count', 'v5_crown_index', 'v5_semantics'],
            'note': 'Downstream static exports should evaluate native shape keys at the selected preset before geometry LOD; never remove individual faces of a surviving leaf.',
        },
        'lobes': lobes, 'primary_terminal_connections': terminals, 'materials': material_changes,
        'preserved': [
            'SkyTree_MainTrunk_Hollow geometry, all main roots and original 11 primary branch bodies',
            'TREEHOUSE and INTERIOR geometry/transforms, shared door-window joint, furniture, route and cameras',
            'ENV_Control, all native preset actions, timeline, weather, lighting and exposure',
            'Original leaf frost output network and snow_cover linkage',
            '18 original wind rotation driver relationships, reused at real crown-support junctions',
            'Existing useful courtyard furniture, planting, signs and interior life props',
        ],
        'native_animation': {
            'season_colour': 'New actual RGB shader drivers use ENV_Control.season_phase; four cyclic palettes.',
            'season_geometry': 'Only selected individual leaves shrink about their bases in autumn/winter; wood and crown centres remain fixed.',
            'wind': 'Existing 18 pivot drivers plus small local leaf-tip Shape Keys driven by wind_strength and wind_direction.',
            'winter': 'Existing upward-normal frost mix remains connected; no new floating snow caps.',
        },
        'intentional_contacts': 'Embedded wood roots/fork junctions and leaf bases touching their true stems are deliberate botanical connections.',
        'new_lifestyle_prop_count': 0,
        'decoration_decision': 'Existing V2/V4 courtyard and room life details were already sufficient; avoid adding more scattered objects.',
        'main_wood_geometry_mutated': False, 'global_remesh_or_boolean': False,
        'master_saved_by_module': False, 'rendered_by_module': False,
        'limitations': [
            'These are authored comic-scale leaves and engineering branch connections, not film-certified botanical anatomy.',
            'This construction report is not a whole-scene zero-intersection or realtime frame-rate guarantee.',
            'Native Shape Key animation and material frost are Blender features; static GLB support depends on the caller export profile.',
        ],
    }
    scene.frame_set(old_frame, subframe=old_subframe)
    return report
