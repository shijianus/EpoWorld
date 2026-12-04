"""Weld the three roads and the old circular entry apron into one surface.

Usage inside loaded Blender: report = apply(bpy). This module never saves,
exports, renders, changes cameras, or changes materials.
Build-only: Python 3.12, Shapely 2.1.2, NumPy 2.5.5 (GEOS 3.13.1 here).
Install: python3 -m pip install shapely==2.1.2 numpy==2.5.5
Saved native meshes and GLB require none of these dependencies at runtime.

The original three road tops already met at ground +0.035 m, but separate
Solidify rims remained and the fourth Courtyard_Entry cylinder was a raised,
flat overlapping apron. This revision unions ALL FOUR actual XY footprints,
clips the union to Terrain_Main triangles, and builds ONE welded top with
ONE downward Solidify. Original source names remain as object/empty aliases.
Only the two apron-side planter assemblies receive any required vertical
contact correction. No route, terrain, furniture, color or other prop changes.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile

VERSION = 'v3-road-junction-2-welded-apron'
ROAD_NAMES = ('Road_Ring_Continuous', 'Courtyard_Ring', 'Road_Approach', 'Courtyard_Entry')
PRIMARY = ROAD_NAMES[0]
HEIGHT_OFFSET = 0.035
CONTACT_THICKNESS = 0.065
WELD_DECIMALS = 6


def _polygon_parts(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == 'Polygon':
        yield geometry
    elif hasattr(geometry, 'geoms'):
        for part in geometry.geoms:
            yield from _polygon_parts(part)


def _planar(input_path, output_path):
    import sys
    # Optional host construction cache is outside the delivered package.
    cache = Path(__file__).resolve().parents[3]/'road_build_python'
    if cache.is_dir():
        sys.path.insert(0, str(cache))
    import shapely
    from shapely.geometry import Polygon
    from shapely.ops import unary_union, triangulate
    from shapely import geos_version_string, constrained_delaunay_triangles
    source = json.loads(Path(input_path).read_text())
    original = {}
    for road in source['roads']:
        polygons = []
        for face in road['faces']:
            polygon = Polygon([(road['vertices'][i][0], road['vertices'][i][1]) for i in face])
            if not polygon.is_valid:
                polygon = polygon.buffer(0)
            if not polygon.is_empty and polygon.area > 1e-10:
                polygons.append(polygon)
        original[road['name']] = unary_union(polygons)
    network = unary_union(list(original.values()))
    bounds = network.bounds
    overlaps = []
    for i, a in enumerate(ROAD_NAMES):
        for b in ROAD_NAMES[i+1:]:
            area = original[a].intersection(original[b]).area
            if area > 1e-10:
                overlaps.append({'objects': [a, b], 'overlapping_top_area_m2': round(area, 9)})
    cells = []
    used_terrain = set()
    for ti, tri in enumerate(source['terrain_triangles']):
        coords = [source['terrain_vertices'][i] for i in tri]
        xs = [p[0] for p in coords]; ys = [p[1] for p in coords]
        if max(xs) < bounds[0] or min(xs) > bounds[2] or max(ys) < bounds[1] or min(ys) > bounds[3]:
            continue
        ground = Polygon([(p[0], p[1]) for p in coords])
        if ground.area < 1e-10 or not network.intersects(ground):
            continue
        for polygon in _polygon_parts(network.intersection(ground)):
            if polygon.area < 1e-10:
                continue
            pieces = [polygon]
            if polygon.interiors:
                # Intersect Delaunay cells back with the actual polygon. A
                # centroid-only filter could omit concave boundary regions.
                pieces = [p for cell in triangulate(polygon)
                          for p in _polygon_parts(cell.intersection(polygon)) if p.area > 1e-10]
            for piece in pieces:
                if piece.interiors:
                    raise RuntimeError('Unresolved hole in road/terrain cell')
                # Constrained triangles retain collinear boundary vertices.
                # Omitting one here would leave a T-junction interpreted by
                # Solidify as an internal rim despite coincident surfaces.
                for triangle in _polygon_parts(constrained_delaunay_triangles(piece)):
                    loop = [[float(x), float(y)] for x, y in list(triangle.exterior.coords)[:-1]]
                    if len(loop) == 3 and triangle.area > 1e-12:
                        cells.append({'terrain': ti, 'loop': loop})
                        used_terrain.add(ti)
    report = {
        'build_dependencies': {'system_python': sys.version.split()[0], 'shapely': shapely.__version__, 'geos': str(geos_version_string)},
        'original_union_area_m2': round(network.area, 9),
        'original_sum_area_m2': round(sum(p.area for p in original.values()), 9),
        'overlaps_removed': overlaps,
        'terrain_triangle_cells_used': len(used_terrain),
        'object_areas_m2': {name: round(original[name].area, 9) for name in ROAD_NAMES},
        'result_top_surface_area_xy_m2': round(sum(Polygon(c['loop']).area for c in cells), 9),
    }
    Path(output_path).write_text(json.dumps({'cells': cells, 'report': report}))


def _sample_ground(point, triangle, vertices, normals):
    x, y = point
    a, b, c = [vertices[i] for i in triangle]
    denominator = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
    u = ((b[1]-c[1])*(x-c[0]) + (c[0]-b[0])*(y-c[1])) / denominator
    v = ((c[1]-a[1])*(x-c[0]) + (a[0]-c[0])*(y-c[1])) / denominator
    weights = (u, v, 1-u-v)
    z = sum(w*p[2] for w, p in zip(weights, (a, b, c))) + HEIGHT_OFFSET
    normal = [sum(weights[j]*normals[triangle[j]][k] for j in range(3)) for k in range(3)]
    return (x, y, z), normal


def _seat_apron_planters(bpy, road, terrain_vertices, terrain_triangles):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    top = BVHTree.FromPolygons([road.matrix_world@v.co for v in road.data.vertices],
                              [list(p.vertices) for p in road.data.polygons])
    ground = BVHTree.FromPolygons(terrain_vertices, terrain_triangles, all_triangles=True)
    changes = []
    specs = (
        ('V2_Garden_Entrance_Planter_Group', 'V2_Garden_Entrance_Hero_Pot_Ceramic_Wall'),
        ('V2_Garden_Entrance_Secondary_Planter', 'V2_Garden_Entrance_Teal_Pot_Ceramic_Wall'),
    )
    for root_name, support_name in specs:
        root = bpy.data.objects.get(root_name); support = bpy.data.objects.get(support_name)
        if root is None or support is None:
            continue
        evaluated = support.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            vertices = [evaluated.matrix_world@v.co for v in mesh.vertices]
        finally:
            evaluated.to_mesh_clear()
        bottom = min(v.z for v in vertices)
        samples = [v for v in vertices if v.z < bottom+.006]
        gaps = []; paved_points = 0
        for p in samples:
            hit, _, _, _ = top.ray_cast(Vector((p.x, p.y, 20)), Vector((0, 0, -1)), 50)
            if hit is not None:
                paved_points += 1
            else:
                hit, _, _, _ = ground.ray_cast(Vector((p.x, p.y, 20)), Vector((0, 0, -1)), 50)
            if hit is not None:
                gaps.append(float(p.z-hit.z))
        if not gaps or not paved_points:
            changes.append({'assembly': root_name, 'support': support_name,
                            'whole_assembly_vertical_delta_m': 0.0, 'paved_contact_samples': paved_points,
                            'reason': 'Support remains outside the four paved footprints; existing terrain contact retained.',
                            'xy_and_rotation_changed': False})
            continue
        correction = -max(gaps)-.004
        if abs(correction) > .25:
            raise RuntimeError('Unexpected apron planter correction exceeds 0.25 m: '+root_name)
        matrix = root.matrix_world.copy(); matrix.translation.z += correction
        root.matrix_world = matrix
        bpy.context.view_layer.update()
        changes.append({'assembly': root_name, 'support': support_name,
                        'whole_assembly_vertical_delta_m': round(correction, 7),
                        'paved_contact_samples': paved_points,
                        'before_contact_gap_range_m': [round(min(gaps), 7), round(max(gaps), 7)],
                        'after_contact_gap_range_m': [round(min(gaps)+correction, 7), round(max(gaps)+correction, 7)],
                        'xy_and_rotation_changed': False})
    return changes


def apply(bpy):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    scene = bpy.context.scene
    text_name = 'V3_Road_Junction_Report.json'
    if scene.get('V3_Road_Junction_Repair') == VERSION:
        text = bpy.data.texts.get(text_name)
        if text:
            return json.loads(text.as_string())
        raise RuntimeError('Road repair marker exists without its report')
    terrain = bpy.data.objects['Terrain_Main']; terrain.data.calc_loop_triangles()
    terrain_normal_matrix = terrain.matrix_world.to_3x3().inverted().transposed()
    terrain_vertices = [list(terrain.matrix_world@v.co) for v in terrain.data.vertices]
    terrain_normals = [list((terrain_normal_matrix@v.normal).normalized()) for v in terrain.data.vertices]
    terrain_triangles = [list(t.vertices) for t in terrain.data.loop_triangles]
    roads = []; old_info = []; material_set = set()
    for name in ROAD_NAMES:
        obj = bpy.data.objects[name]
        if obj.type != 'MESH':
            raise RuntimeError('Expected source road/apron mesh: '+name)
        normal_matrix = obj.matrix_world.to_3x3().inverted().transposed()
        top_faces = [p for p in obj.data.polygons if (normal_matrix@p.normal).z > .25]
        roads.append({'name': name, 'vertices': [list(obj.matrix_world@v.co) for v in obj.data.vertices],
                      'faces': [list(p.vertices) for p in top_faces]})
        for p in top_faces:
            material_set.add(obj.data.materials[p.material_index])
        old_info.append({'source_object': name, 'source_mesh': obj.data.name,
                         'source_top_polygons': len(top_faces), 'source_total_polygons': len(obj.data.polygons),
                         'source_z_range_m': [round(min((obj.matrix_world@v.co).z for v in obj.data.vertices), 7),
                                              round(max((obj.matrix_world@v.co).z for v in obj.data.vertices), 7)]})
    if len(material_set) != 1:
        raise RuntimeError('The welded apron operation requires the observed shared material; source material regions differ')
    material = next(iter(material_set))
    source = {'roads': roads, 'terrain_vertices': terrain_vertices, 'terrain_triangles': terrain_triangles}
    with tempfile.TemporaryDirectory(prefix='skytree_road_union_') as directory:
        inp = Path(directory)/'source.json'; out = Path(directory)/'result.json'
        inp.write_text(json.dumps(source))
        process = subprocess.run(['python3', str(Path(__file__).resolve()), '--planar', str(inp), str(out)],
                                 text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if process.returncode:
            raise RuntimeError('Road footprint union failed: '+process.stderr[-3000:])
        result = json.loads(out.read_text())
    primary = bpy.data.objects[PRIMARY]
    inverse = primary.matrix_world.inverted()
    local_normal_matrix = primary.matrix_world.to_3x3().transposed()
    vertices = []; normals = []; faces = []; lookup = {}; input_loop_points = 0
    for cell in result['cells']:
        loop = []
        for xy in cell['loop']:
            input_loop_points += 1
            world, normal = _sample_ground(xy, terrain_triangles[cell['terrain']], terrain_vertices, terrain_normals)
            key = (round(world[0], WELD_DECIMALS), round(world[1], WELD_DECIMALS))
            index = lookup.get(key)
            if index is None:
                index = len(vertices); lookup[key] = index
                vertices.append(tuple(inverse@Vector(world)))
                normals.append(tuple((local_normal_matrix@Vector(normal)).normalized()))
            if not loop or loop[-1] != index:
                loop.append(index)
        if len(loop) > 1 and loop[0] == loop[-1]:
            loop.pop()
        if len(loop) < 3:
            continue
        polygon = [Vector(vertices[i]) for i in loop]
        coordinate_index = {tuple(v): i for v, i in zip(polygon, loop)}
        for triangle in tessellate_polygon([polygon]):
            ids = [loop[v] if isinstance(v, int) else coordinate_index[tuple(v)] for v in triangle]
            a, b, c = [Vector(vertices[i]) for i in ids]
            n = (b-a).cross(c-a)
            if n.length_squared < 1e-20:
                continue
            if n.z < 0:
                ids.reverse()
            faces.append(tuple(ids))
    if not faces:
        raise RuntimeError('Unexpected empty unified road/apron surface')
    mesh = bpy.data.meshes.new('V3_Road_And_Apron_Welded_Surface')
    mesh.from_pydata(vertices, [], faces); mesh.materials.append(material); mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.normals_split_custom_set_from_vertices(normals)
    old_mesh = primary.data; primary.data = mesh
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    # One modifier creates walls only around the actual combined exterior and
    # the network's intentional grass islands, never at former road junctions.
    for modifier in list(primary.modifiers):
        if modifier.type == 'SOLIDIFY':
            primary.modifiers.remove(modifier)
    solidify = primary.modifiers.new('V3_Road_Ground_Contact', 'SOLIDIFY')
    solidify.thickness = CONTACT_THICKNESS; solidify.offset = -1.0
    solidify.use_even_offset = True
    primary['V3_Road_Junction_Repair'] = VERSION
    primary['V3_Road_Source_Objects'] = json.dumps(list(ROAD_NAMES))
    for info in old_info:
        name = info['source_object']; info['result_mesh_object'] = PRIMARY
        info['materials_retained'] = [material.name]
        if name == PRIMARY:
            info['source_alias_type'] = 'MESH'
            continue
        obj = bpy.data.objects[name]; old_mesh = obj.data
        world = obj.matrix_world.copy(); collections = list(obj.users_collection)
        children = [(c, c.matrix_world.copy()) for c in obj.children]
        bpy.data.objects.remove(obj, do_unlink=True)
        alias = bpy.data.objects.new(name, None)
        for collection in collections:
            collection.objects.link(alias)
        alias.empty_display_type = 'PLAIN_AXES'; alias.empty_display_size = .15
        alias.parent = primary; alias.matrix_world = world
        alias['V3_Road_Source_Alias'] = PRIMARY
        alias['V3_Road_Junction_Repair'] = VERSION
        alias['former_footprint_xy_area_m2'] = result['report']['object_areas_m2'][name]
        for child, child_world in children:
            child.parent = alias; child.matrix_world = child_world
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
        info['source_alias_type'] = 'EMPTY'
    bpy.context.view_layer.update()
    planter_changes = _seat_apron_planters(bpy, primary, terrain_vertices, terrain_triangles)
    report = {'version': VERSION,
              'scope': 'Three roads plus the previously raised circular entry apron; vertical contact correction of the two named entrance planter assemblies only.',
              'method': 'Exact XY union of four actual top footprints; clipped to actual Terrain_Main triangles; shared vertices welded at 1 micrometre XY precision; one top mesh and one downward Solidify; no internal junction rims.',
              'height_offset_m': HEIGHT_OFFSET, 'downward_contact_thickness_m': CONTACT_THICKNESS,
              'objects': old_info, 'result_mesh_object': PRIMARY,
              'result_vertices': len(mesh.vertices), 'result_polygons': len(mesh.polygons),
              'input_cell_corner_references': input_loop_points, 'shared_corner_references_welded': input_loop_points-len(mesh.vertices),
              'planter_contact_adjustments': planter_changes,
              'material_datablocks_changed': False, 'terrain_changed': False,
              'route_or_other_furniture_changed': False, 'runtime_dependencies': [], 'build': result['report']}
    scene['V3_Road_Junction_Repair'] = VERSION
    text = bpy.data.texts.get(text_name) or bpy.data.texts.new(text_name)
    text.clear(); text.write(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == '__main__':
    import sys
    if '--planar' not in sys.argv:
        raise SystemExit('Import and call apply(bpy); this module never saves Master.')
    offset = sys.argv.index('--planar')
    _planar(sys.argv[offset+1], sys.argv[offset+2])
