from math import atan2, cos, pi, sin
from pathlib import Path
import random

import bpy
from mathutils import Vector


PACKAGE = Path(__file__).resolve().parents[1]
WORK = PACKAGE.parent / 'work'
TAU = 2 * pi
COLLECTIONS = {}
MAT = {}
RNG = random.Random(37519)


def linear(hex_code):
    values = [int(hex_code[index:index + 2], 16) / 255 for index in (0, 2, 4)]
    return tuple(value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4 for value in values) + (1,)


def collection(name):
    if name not in COLLECTIONS:
        group = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(group)
        COLLECTIONS[name] = group
    return COLLECTIONS[name]


def place(name, data, group):
    obj = bpy.data.objects.new(name, data)
    if group:
        collection(group).objects.link(obj)
    return obj


def mesh_data(name, vertices, faces, keys=(), slots=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    for key in keys:
        data.materials.append(MAT[key])
    if slots is not None and len(slots):
        data.polygons.foreach_set('material_index', slots)
    if smooth and faces:
        data.polygons.foreach_set('use_smooth', [True] * len(faces))
    return data


def mesh(name, vertices, faces, keys, group, slots=None, smooth=False):
    return place(name, mesh_data(name, vertices, faces, keys, slots, smooth), group)


def array_attr(data, name, kind, values):
    attribute = data.attributes.new(name, kind, 'POINT')
    if kind in ('FLOAT_VECTOR', 'FLOAT_COLOR'):
        attribute.data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'color', [value for item in values for value in item])
    else:
        attribute.data.foreach_set('value', values)
    return attribute


def apply_modifier(obj, modifier):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def difference(obj, cutter):
    modifier = obj.modifiers.new('Carved opening', 'BOOLEAN')
    modifier.operation = 'DIFFERENCE'
    modifier.solver = 'EXACT'
    modifier.object = cutter
    apply_modifier(obj, modifier)
    bpy.data.objects.remove(cutter, do_unlink=True)


def cube_arrays(center, dimensions, yaw=0):
    half_x, half_y, half_z = (size / 2 for size in dimensions)
    local = [(-half_x, -half_y, -half_z), (half_x, -half_y, -half_z), (half_x, half_y, -half_z), (-half_x, half_y, -half_z),
             (-half_x, -half_y, half_z), (half_x, -half_y, half_z), (half_x, half_y, half_z), (-half_x, half_y, half_z)]
    vertices = [transform(vertex, center, yaw) for vertex in local]
    return vertices, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def transform(point, origin=(0, 0, 0), yaw=0):
    return (origin[0] + cos(yaw) * point[0] - sin(yaw) * point[1],
            origin[1] + sin(yaw) * point[0] + cos(yaw) * point[1], origin[2] + point[2])


def beveled(obj, width):
    if width > 0:
        bevel = obj.modifiers.new('Soft edges', 'BEVEL')
        bevel.width = width
        bevel.segments = 3
        bevel.limit_method = 'ANGLE'
        bevel.harden_normals = True
    return obj


def box(name, center, size, key, group, bevel=.05, yaw=0):
    vertices, faces = cube_arrays((0, 0, 0), size)
    obj = beveled(mesh(name, vertices, faces, [key], group), bevel)
    obj.location = center
    obj.rotation_euler.z = yaw
    return obj


def beam(name, start, end, width, depth, key, group, bevel=.03):
    axis = Vector(end) - Vector(start)
    obj = box(name, (Vector(start) + Vector(end)) / 2, (width, depth, axis.length), key, group, bevel)
    obj.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
    return obj


class Batch:
    def __init__(self, keys):
        self.vertices, self.faces, self.slots = [], [], []
        self.keys = keys

    def add(self, vertices, faces, slot=0):
        base = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(base + item for item in face) for face in faces)
        self.slots.extend([slot] * len(faces))

    def object(self, name, group, smooth=False):
        return mesh(name, self.vertices, self.faces, self.keys, group, self.slots, smooth)


def catmull(points, subdivisions):
    vectors = list(map(Vector, points))
    result = []
    for index in range(len(vectors) - 1):
        previous, start = vectors[max(0, index - 1)], vectors[index]
        end, following = vectors[index + 1], vectors[min(len(vectors) - 1, index + 2)]
        for step in range(subdivisions):
            fraction = step / subdivisions
            result.append(.5 * ((2 * start) + (-previous + end) * fraction +
                                (2 * previous - 5 * start + 4 * end - following) * fraction**2 +
                                (-previous + 3 * start - 3 * end + following) * fraction**3))
    result.append(vectors[-1])
    return result


def tube_arrays(points, sides=12, squash=1, ripple=.08, subdivisions=5):
    profile = catmull(points, subdivisions)
    vertices = []
    for index, sample in enumerate(profile):
        direction = (profile[min(index + 1, len(profile) - 1)] - profile[max(0, index - 1)]).to_3d().normalized()
        lateral = direction.cross(Vector((0, 1, 0))).normalized()
        if lateral.length < .1:
            lateral = direction.cross(Vector((1, 0, 0))).normalized()
        vertical = direction.cross(lateral)
        for side in range(sides):
            angle = TAU * side / sides
            radius = max(.012, sample[3]) * (1 + ripple * (.6 * sin(angle * 3 + index * .19) + .4 * cos(angle * 5 - index * .12)))
            vertices.append(sample.to_3d() + radius * (lateral * cos(angle) + vertical * (squash * sin(angle))))
    faces = [(index * sides + side, index * sides + (side + 1) % sides, (index + 1) * sides + (side + 1) % sides,
              (index + 1) * sides + side) for index in range(len(profile) - 1) for side in range(sides)]
    faces.extend([tuple(reversed(range(sides))), tuple(range(len(vertices) - sides, len(vertices)))])
    return vertices, faces


def tube(name, points, key, group, sides=12, squash=1, ripple=.08, subdivisions=5):
    vertices, faces = tube_arrays(points, sides, squash, ripple, subdivisions)
    return mesh(name, vertices, faces, [key], group, smooth=True)


def loft(name, rings, key, group, sides=48, deform=None):
    vertices = []
    for level, (center_x, center_y, height, span_x, span_y) in enumerate(rings):
        for side in range(sides):
            angle = TAU * side / sides
            perturb = deform(angle, level, height) if deform else 1
            vertices.append((center_x + span_x * cos(angle) * perturb, center_y + span_y * sin(angle) * perturb, height))
    faces = [(level * sides + side, level * sides + (side + 1) % sides, (level + 1) * sides + (side + 1) % sides,
              (level + 1) * sides + side) for level in range(len(rings) - 1) for side in range(sides)]
    faces.extend([tuple(reversed(range(sides))), tuple(range(len(vertices) - sides, len(vertices)))])
    return mesh(name, vertices, faces, [key], group, smooth=True)


def puff_arrays(center, scale, yaw, seed, rings=11, sides=22, rough=.13):
    vertices = [transform((0, 0, -scale[2]), center, yaw)]
    for ring in range(1, rings):
        latitude = -pi / 2 + pi * ring / rings
        for side in range(sides):
            angle = TAU * side / sides
            wave = (sin(angle * 3 + latitude * 4 + seed) + .54 * sin(angle * 7 - latitude * 8 - seed) +
                    .35 * cos(angle * 11 + latitude * 7 + seed) + .23 * sin(latitude * 19 + angle * 5))
            radius = 1 + rough * wave
            local = (scale[0] * cos(latitude) * cos(angle) * radius, scale[1] * cos(latitude) * sin(angle) * radius,
                     scale[2] * (sin(latitude) + .19 * cos(latitude) * wave * rough))
            vertices.append(transform(local, center, yaw))
    vertices.append(transform((0, 0, scale[2]), center, yaw))
    faces = [(0, 1 + (side + 1) % sides, 1 + side) for side in range(sides)]
    faces.extend((1 + ring * sides + side, 1 + ring * sides + (side + 1) % sides,
                  1 + (ring + 1) * sides + (side + 1) % sides, 1 + (ring + 1) * sides + side)
                 for ring in range(rings - 2) for side in range(sides))
    last = len(vertices) - 1 - sides
    faces.extend((last + side, last + (side + 1) % sides, len(vertices) - 1) for side in range(sides))
    return vertices, faces


def puff(name, center, scale, key, group, yaw=0, seed=0, rings=11, sides=22, rough=.10):
    vertices, faces = puff_arrays((0, 0, 0), scale, 0, seed, rings, sides, rough)
    obj = mesh(name, vertices, faces, [key], group, smooth=True)
    obj.location = center
    obj.rotation_euler.z = yaw
    return obj


def arch_profile(width, spring, rise, bottom=0, segments=20):
    return [(-width, bottom), (width, bottom)] + [(width * cos(pi * index / segments), spring + rise * sin(pi * index / segments)) for index in range(segments + 1)]


def extruded_arch(name, origin, yaw, width, spring, rise, front, back, key, group, bottom=0):
    profile = arch_profile(width, spring, rise, bottom)
    size = len(profile)
    vertices = [transform((point[0], depth, point[1]), origin, yaw) for depth in (front, back) for point in profile]
    faces = [tuple(range(size)), tuple(reversed(range(size, size * 2)))]
    faces.extend((index, size + index, size + (index + 1) % size, (index + 1) % size) for index in range(size))
    return mesh(name, vertices, faces, [key], group)


def arch_trim(name, origin, yaw, width, spring, rise, border, front, back, key, group, sill=False):
    inner = arch_profile(width, spring, rise, 0)
    outer = arch_profile(width + border, spring, rise + border, -border if sill else 0)
    rings = (inner[1:] + inner[:1], outer[1:] + outer[:1])
    if sill:
        rings = tuple(ring + ring[:1] for ring in rings)
    vertices = [transform((point[0], depth, point[1]), origin, yaw) for depth in (front, back) for ring in rings for point in ring]
    size = len(rings[0])
    faces = []
    for index in range(size - 1):
        faces.extend([(index, index + 1, size + index + 1, size + index),
                      (2 * size + index + 1, 2 * size + index, 3 * size + index, 3 * size + index + 1),
                      (index + 1, index, 2 * size + index, 2 * size + index + 1),
                      (size + index, size + index + 1, 3 * size + index + 1, 3 * size + index)])
    faces += [(0, size, 3 * size, 2 * size), (size - 1, 3 * size - 1, 4 * size - 1, 2 * size - 1)]
    return beveled(mesh(name, vertices, faces, [key], group), .024)


def camera(name, location, target, lens=32):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_end = 720
    data.clip_start = .055
    obj = place(name, data, 'CAMERAS')
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj


def lamp(name, group, kind, location, energy, color, target=None, size=2):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if kind == 'AREA':
        data.shape = 'DISK'
        data.size = size
    elif kind == 'POINT':
        data.shadow_soft_size = size
    obj = place(name, data, group)
    obj.location = location
    if target is not None:
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj
