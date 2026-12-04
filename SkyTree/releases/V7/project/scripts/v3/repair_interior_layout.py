"""Repair the existing V2 interior layout in the loaded Blender scene.

Call ``report = apply(bpy)`` after the root/tree cavity repair.  This module
does not load or save a .blend file, change cameras, change any materials,
or register callbacks.  All measurements use evaluated mesh vertices;
curves are converted temporarily for measurement, never their loose boxes.

The room dimensions and furniture placement are this project's engineering
reconstruction, not dimensions established by the film reference frames.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


REPAIR_VERSION = "V3_Interior_Layout_2026-12-01"
FLOOR_Z = 0.625
INNER_LINING_R = 3.44
ROOM_CAVITY_R = 3.62
CLEAR_CORRIDOR = ((-0.60, -5.10, 0.685), (0.60, 2.20, 2.70))


def _is_furniture(obj):
    name = obj.name
    return (
        name.startswith(("Sofa_", "Tea_Table_", "Teapot_", "Tea_Saucer",
                         "Bookcase_", "Book_", "Desk_", "Stool_",
                         "Paper_On_Desk", "V3_Interior_Sofa_Foot_"))
        or name.startswith(("V2_Interior_Hollow_Teacup_", "V2_Interior_Tea_Surface_",
                            "V2_Interior_Cup_", "V2_Interior_Cushion_Seam_",
                            "V2_Interior_Tea_Table_Rim", "V2_Interior_Book_Foil_"))
    )


def _family(name):
    if name.startswith(("Sofa_", "V2_Interior_Cushion_Seam_", "V3_Interior_Sofa_Foot_")):
        return "sofa"
    if name.startswith(("Bookcase_", "Book_", "V2_Interior_Book_Foil_")):
        return "bookcase"
    if name.startswith(("Desk_Stool", "Stool_")):
        return "stool"
    if name.startswith(("Desk_", "Paper_On_Desk")):
        return "desk"
    if name.startswith(("Tea_Table_", "Teapot_", "Tea_Saucer", "V2_Interior_Hollow_Teacup_",
                        "V2_Interior_Tea_Surface_", "V2_Interior_Cup_", "V2_Interior_Tea_Table_Rim")):
        return "tea_table"
    return None


def _evaluated_surface(obj, depsgraph):
    if obj.type not in {"MESH", "CURVE", "SURFACE", "FONT"}:
        return None
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh(preserve_all_data_layers=False, depsgraph=depsgraph)
    try:
        if mesh is None or not mesh.vertices:
            return None
        mesh.calc_loop_triangles()
        verts = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
        minimum = tuple(min(p[i] for p in verts) for i in range(3))
        maximum = tuple(max(p[i] for p in verts) for i in range(3))
        return {
            "name": obj.name,
            "vertices": verts,
            "triangles": triangles,
            "bbox": (minimum, maximum),
            "bvh": BVHTree.FromPolygons(verts, triangles, all_triangles=True, epsilon=0.0),
            "radius": max(math.hypot(p.x, p.y) for p in verts),
        }
    finally:
        evaluated.to_mesh_clear()


def _surfaces(bpy, objects):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for obj in objects:
        if obj.hide_render:
            continue
        surface = _evaluated_surface(obj, graph)
        if surface:
            result[obj.name] = surface
    return result


def _summary(surface):
    return {
        "bbox_m": [[round(v, 6) for v in p] for p in surface["bbox"]],
        "evaluated_vertices": len(surface["vertices"]),
        "max_radius_xy_m": round(surface["radius"], 6),
        "cavity_radial_clearance_m": round(ROOM_CAVITY_R - surface["radius"], 6),
        "lining_radial_clearance_m": round(INNER_LINING_R - surface["radius"], 6),
    }


def _overlap_bounds(first, second, epsilon=0.0):
    return all(first[0][i] <= second[1][i] + epsilon and
               first[1][i] >= second[0][i] - epsilon for i in range(3))


def _clip_triangle_to_box(triangle, minimum, maximum):
    """Actual surface/box overlap; bounding boxes alone are only a broad phase."""
    polygon = list(triangle)
    for axis in range(3):
        for bound, direction in ((minimum[axis], 1.0), (maximum[axis], -1.0)):
            if not polygon:
                return False
            clipped = []
            previous = polygon[-1]
            previous_distance = direction * (previous[axis] - bound)
            for current in polygon:
                current_distance = direction * (current[axis] - bound)
                if (current_distance >= 0) != (previous_distance >= 0):
                    factor = previous_distance / (previous_distance - current_distance)
                    clipped.append(previous.lerp(current, factor))
                if current_distance >= 0:
                    clipped.append(current)
                previous, previous_distance = current, current_distance
            polygon = clipped
    return bool(polygon)


def _corridor_intersections(surfaces):
    result = []
    for name, surface in surfaces.items():
        if not _family(name) or not _overlap_bounds(surface["bbox"], CLEAR_CORRIDOR):
            continue
        verts = surface["vertices"]
        count = sum(_clip_triangle_to_box([verts[i] for i in face], *CLEAR_CORRIDOR)
                    for face in surface["triangles"])
        if count:
            result.append({"object": name, "clipped_surface_triangles": count})
    return result


def _cross_family_intersections(surfaces):
    names = [n for n in surfaces if _family(n)]
    results = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if _family(a) == _family(b):
                continue
            sa, sb = surfaces[a], surfaces[b]
            if not _overlap_bounds(sa["bbox"], sb["bbox"]):
                continue
            intersections = sa["bvh"].overlap(sb["bvh"])
            if intersections:
                results.append({"a": a, "b": b, "surface_triangle_pairs": len(intersections)})
    return results


def _wall_intersections(surfaces):
    walls = [n for n in surfaces if n.startswith(("Interior_Wall_Stave_", "V2_Interior_Wall_Trim_",
                                                 "V2_Interior_Window_Ledge_", "V2_Interior_Window_Reveal_"))]
    result = []
    for n, surface in surfaces.items():
        if not _family(n):
            continue
        for wall_name in walls:
            wall = surfaces[wall_name]
            if not _overlap_bounds(surface["bbox"], wall["bbox"]):
                continue
            overlap = surface["bvh"].overlap(wall["bvh"])
            if overlap:
                result.append({"furniture": n, "wall_detail": wall_name,
                               "surface_triangle_pairs": len(overlap)})
    return result


def _joined_surface(surfaces, names, label):
    vertices, triangles = [], []
    for name in names:
        s = surfaces.get(name)
        if not s:
            continue
        offset = len(vertices)
        vertices.extend(s["vertices"])
        triangles.extend(tuple(i + offset for i in t) for t in s["triangles"])
    if not vertices:
        return None
    return {"name": label, "vertices": vertices, "triangles": triangles,
            "bvh": BVHTree.FromPolygons(vertices, triangles, all_triangles=True)}


def _contact(item, support, max_probe=0.25):
    """Cast from actual lowest evaluated vertices onto the actual support mesh."""
    if not item or not support:
        return None
    bottom = min(p.z for p in item["vertices"])
    points = [v for v in item["vertices"] if v.z <= bottom + 0.00005]
    gaps = []
    for p in points:
        hit, normal, index, distance = support["bvh"].ray_cast(
            Vector((p.x, p.y, p.z + 0.025)), Vector((0, 0, -1)), max_probe + 0.025)
        if hit is not None:
            gaps.append(p.z - hit.z)
    return {
        "object": item["name"], "support": support["name"],
        "lowest_surface_z_m": round(bottom, 6),
        "lowest_surface_vertex_samples": len(points), "supported_samples": len(gaps),
        "signed_contact_gap_m": [round(min(gaps), 6), round(max(gaps), 6)] if gaps else None,
        "supporting_contact_observed": bool(gaps and abs(min(gaps)) <= 0.0005),
        "interpretation": "Positive gap is separation; negative is penetration. Samples use evaluated mesh bottom vertices and downward surface rays.",
    }


def _contacts(surfaces):
    floor = _joined_surface(surfaces, [n for n in surfaces if n.startswith("Floor_Plank_")], "Wood_floor_actual_meshes")
    records = []
    def add(item, support):
        if item in surfaces and support:
            result = _contact(surfaces[item], support)
            if result:
                records.append(result)
    for name in surfaces:
        if name.startswith(("Desk_Leg", "Stool_Leg", "Bookcase_Side", "V3_Interior_Sofa_Foot_")):
            add(name, floor)
        elif name.startswith("Tea_Table_Leg"):
            add(name, surfaces.get("Rug_Oval"))
    if not any(n.startswith("V3_Interior_Sofa_Foot_") for n in surfaces):
        add("Sofa_Timber_Base", floor)
    add("Teapot_Body", surfaces.get("Tea_Table_Top"))
    for i, suffix in enumerate(("", ".001")):
        add("Tea_Saucer" + suffix, surfaces.get("Tea_Table_Top"))
        add("V2_Interior_Hollow_Teacup_%02d" % i, surfaces.get("Tea_Saucer" + suffix))
    papers = sorted(n for n in surfaces if n.startswith("Paper_On_Desk"))
    previous = surfaces.get("Desk_Top")
    for name in papers:
        add(name, previous)
        previous = surfaces[name]
    for name in surfaces:
        if name.startswith("Book_"):
            row = int(name.split("_")[1])
            shelf = "Bookcase_Shelf" + (".%03d" % row if row else "")
            add(name, surfaces.get(shelf))
    return records


def diagnose(bpy):
    """Bounded diagnosis of only the current room and its furniture."""
    collection = bpy.data.collections.get("INTERIOR")
    if collection is None:
        raise RuntimeError("INTERIOR collection is required for this project-specific repair.")
    surfaces = _surfaces(bpy, collection.all_objects)
    furniture = {n: s for n, s in surfaces.items() if _family(n)}
    family_summary = {}
    for family in ("sofa", "tea_table", "bookcase", "desk", "stool"):
        own = [s for n, s in furniture.items() if _family(n) == family]
        if own:
            largest = max(own, key=lambda s: s["radius"])
            family_summary[family] = {
                "object_count": len(own),
                "largest_radius_object": largest["name"],
                "max_radius_xy_m": round(largest["radius"], 6),
                "conservative_lining_clearance_m": round(INNER_LINING_R - largest["radius"], 6),
            }
    return {
        "method": "Evaluated mesh vertices and triangles, including curve to_mesh conversion; BVH surface intersections and support ray casts. No Curve.bound_box measurements.",
        "scope": "Interior furniture, room lining/window reveals, tabletop props and supports. Root/trunk cavity and exterior entry repairs are coordinated separately.",
        "floor_nominal_top_m": FLOOR_Z,
        "room_cavity_radius_m": ROOM_CAVITY_R,
        "lining_inner_radius_assumption_m": INNER_LINING_R,
        "corridor_box_m": [list(p) for p in CLEAR_CORRIDOR],
        "corridor_width_m": 1.2,
        "furniture_surfaces": {n: _summary(s) for n, s in furniture.items()},
        "furniture_families": family_summary,
        "corridor_surface_intersections": _corridor_intersections(surfaces),
        "different_furniture_family_surface_intersections": _cross_family_intersections(surfaces),
        "furniture_vs_wall_detail_surface_intersections": _wall_intersections(surfaces),
        "support_contacts": _contacts(surfaces),
        "measurement_limits": [
            "The radial lining clearance is a conservative circular-envelope distance, not a claim that every wall is an exact cylinder.",
            "Surface intersection counts identify actual crossing triangles; intended joins within one furniture assembly are excluded.",
            "Support rays sample the actual lowest mesh vertices; they do not imply a physical collision controller.",
            "A supported foot or book can bridge a floor seam or the shelf's bevel: its minimum contact gap is zero while other edge samples remain above that bevel.",
        ],
    }


def _transform_group(objects, matrix, changed):
    selected = {obj.name for obj in objects}
    roots = [obj for obj in objects if obj.parent is None or obj.parent.name not in selected]
    for obj in roots:
        obj.matrix_world = matrix @ obj.matrix_world
        changed.add(obj.name)
    for obj in objects:
        changed.add(obj.name)


def _move(objects, delta, changed):
    _transform_group(objects, Matrix.Translation(Vector(delta)), changed)


def _foot(bpy, name, center, dimensions, material, collection):
    x, y, z = (d / 2 for d in dimensions)
    vertices = [(-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z),
                (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z)]
    faces = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = center
    if material:
        mesh.materials.append(material)
    bevel = obj.modifiers.new("Soft_wood_edges", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 3
    obj["V3_Repair_Purpose"] = "Real floor support for existing sofa; project reconstruction, not film-evidenced hidden construction."
    return obj


def _bottom(bpy, objects):
    surfaces = _surfaces(bpy, objects)
    return min(s["bbox"][0][2] for s in surfaces.values())


def _top(bpy, obj):
    return _surfaces(bpy, [obj])[obj.name]["bbox"][1][2]


def _place_bottom(bpy, objects, z, changed):
    if objects:
        delta = z - _bottom(bpy, objects)
        _move(objects, (0, 0, delta), changed)
        bpy.context.view_layer.update()
        return delta
    return 0.0


def _rig_metadata(bpy):
    rig = bpy.data.objects.get("FP_Rig")
    camera = bpy.data.objects.get("FP_Start")
    result = {}
    for obj in (rig, camera):
        if obj is None:
            continue
        animation = obj.animation_data
        result[obj.name] = {
            "parent": obj.parent.name if obj.parent else None,
            "location": list(obj.location),
            "rotation_euler": list(obj.rotation_euler),
            "matrix_parent_inverse": [list(row) for row in obj.matrix_parent_inverse],
            "custom_properties": {key: obj[key] for key in obj.keys() if isinstance(obj[key], (str, int, float, bool))},
            "drivers": [{"data_path": d.data_path, "index": d.array_index, "expression": d.driver.expression,
                         "variables": [{"name": v.name, "type": v.type,
                                        "targets": [{"id": t.id.name if t.id else None, "data_path": t.data_path} for t in v.targets]}
                                       for v in d.driver.variables]}
                        for d in animation.drivers] if animation else [],
        }
    result["route_recommendation"] = {
        "change_camera_keys_in_this_module": False,
        "centerline_xy": [[0, -6.05], [0, -3.1], [0, -0.9]],
        "proposed_indoor_eye_z_m": FLOOR_Z + 1.6,
        "note": "Root coordinates entry stairs and camera elevation. Furniture preserves the existing central x=0 room approach and turnaround.",
    }
    return result


def apply(bpy, report_path=None):
    """Apply the repair to the loaded Master; return and write its scoped report.

    The caller owns saving.  Repeated calls in one saved repaired scene are
    harmless because the scene stores the completed repair version.
    """
    scene = bpy.context.scene
    if scene.get("V3_Interior_Layout_Repair") == REPAIR_VERSION:
        return {"version": REPAIR_VERSION, "status": "already_applied", "master_saved_by_module": False}
    original_frame = scene.frame_current
    original_subframe = scene.frame_subframe
    scene.frame_set(1)
    collection = bpy.data.collections.get("INTERIOR")
    if not collection:
        raise RuntimeError("The loaded scene has no INTERIOR collection.")
    objects = list(collection.all_objects)
    before = diagnose(bpy)
    rig = _rig_metadata(bpy)
    changed = set()
    created = []
    operations = []

    # Keep furniture assemblies intact, including V2 curve seams and book foils.
    sofa = [obj for obj in objects if _family(obj.name) == "sofa"]
    _move(sofa, (0.15, -0.20, 0), changed)
    base = bpy.data.objects["Sofa_Timber_Base"]
    base_bottom = _bottom(bpy, [base])
    for index, (x, y) in enumerate(((-2.375,-0.92), (-1.425,-0.92), (-2.375,1.28), (-1.425,1.28))):
        obj = _foot(bpy, "V3_Interior_Sofa_Foot_%02d" % index,
                    (x, y, (FLOOR_Z + base_bottom) / 2),
                    (0.18, 0.20, base_bottom - FLOOR_Z),
                    bpy.data.materials.get("Wood_Edge"), collection)
        created.append(obj.name)
    operations.append({"assembly": "sofa", "translation_m": [0.15, -0.20, 0],
                       "added_floor_supports": created.copy(), "support_bottom_m": FLOOR_Z,
                       "support_top_m": round(base_bottom, 6)})

    bookcase = [obj for obj in objects if _family(obj.name) == "bookcase"]
    _move(bookcase, (0, -0.24, 0), changed)
    side_objects = [obj for obj in bookcase if obj.name.startswith("Bookcase_Side")]
    dz = FLOOR_Z - _bottom(bpy, side_objects)
    _move(bookcase, (0, 0, dz), changed)
    # The gold foil objects are parented to their book; move the book only.
    book_settles = []
    book_surfaces = _surfaces(bpy, [obj for obj in bookcase if obj.name.startswith(("Book_", "Bookcase_Shelf"))])
    for obj in bookcase:
        if obj.name.startswith("Book_"):
            row = int(obj.name.split("_")[1])
            shelf_name = "Bookcase_Shelf" + (".%03d" % row if row else "")
            shift = book_surfaces[shelf_name]["bbox"][1][2] - book_surfaces[obj.name]["bbox"][0][2]
            _move([obj], (0, 0, shift), changed)
            book_settles.append({"book": obj.name, "support": shelf_name, "vertical_shift_m": round(shift, 6)})
    operations.append({"assembly": "bookcase", "translation_m": [0, -0.24, round(dz, 6)],
                       "books_settled_to_actual_shelf_tops": book_settles})

    angle = math.radians(20)
    desk_center = Vector((2.55 * math.cos(angle), 2.55 * math.sin(angle), 0))
    desk_matrix = Matrix.Translation(desk_center) @ Matrix.Rotation(angle, 4, 'Z') @ Matrix.Translation(Vector((-2.6, -1.65, 0)))
    desk = [obj for obj in objects if _family(obj.name) == "desk"]
    _transform_group(desk, desk_matrix, changed)
    legs = [obj for obj in desk if obj.name.startswith("Desk_Leg")]
    dz = FLOOR_Z - _bottom(bpy, legs)
    _move(desk, (0, 0, dz), changed)
    paper_stack = sorted([obj for obj in desk if obj.name.startswith("Paper_On_Desk")], key=lambda obj: obj.name)
    below = bpy.data.objects["Desk_Top"]
    for obj in paper_stack:
        _place_bottom(bpy, [obj], _top(bpy, below), changed)
        below = obj
    operations.append({"assembly": "desk", "center_xy_m": list(desk_center)[:2],
                       "rotation_z_degrees": 20, "floor_contact_adjustment_m": round(dz, 6),
                       "papers": "Individual sheets rest on evaluated desktop/previous sheet surfaces."})

    stool = [obj for obj in objects if _family(obj.name) == "stool"]
    stool_center = Vector((1.45 * math.cos(angle), 1.45 * math.sin(angle), 0))
    _move(stool, (stool_center.x - 2.2, stool_center.y - 0.65, 0), changed)
    stool_legs = [obj for obj in stool if obj.name.startswith("Stool_Leg")]
    stool_dz = FLOOR_Z - _bottom(bpy, stool_legs)
    _move(stool, (0, 0, stool_dz), changed)
    # One angled foot can land exactly on a plank bevel.  Extend that foot by
    # its measured millimetre-scale gap while retaining its upper attachment.
    floor_objects = [obj for obj in objects if obj.name.startswith("Floor_Plank_")]
    floor_surfaces = _surfaces(bpy, floor_objects)
    actual_floor = _joined_surface(floor_surfaces, list(floor_surfaces), "Wood_floor_actual_meshes")
    leg_surfaces = _surfaces(bpy, stool_legs)
    stool_foot_adjustments = []
    for leg in stool_legs:
        surface = leg_surfaces[leg.name]
        contact = _contact(surface, actual_floor)
        if contact and contact["signed_contact_gap_m"]:
            gap = min(contact["signed_contact_gap_m"])
            if 0.00001 < gap < 0.025:
                bottom_z, top_z = surface["bbox"][0][2], surface["bbox"][1][2]
                factor = (top_z - bottom_z + gap) / (top_z - bottom_z)
                matrix = (Matrix.Translation(Vector((0, 0, top_z))) @
                          Matrix.Diagonal(Vector((1, 1, factor, 1))) @
                          Matrix.Translation(Vector((0, 0, -top_z))))
                _transform_group([leg], matrix, changed)
                stool_foot_adjustments.append({"leg": leg.name, "extension_m": gap,
                                                "reason": "Actual floor plank edge bevel below the angled foot."})
    operations.append({"assembly": "stool", "center_xy_m": list(stool_center)[:2],
                       "floor_contact_adjustment_m": round(stool_dz, 6),
                       "individual_foot_surface_adjustments": stool_foot_adjustments})

    tea = [obj for obj in objects if _family(obj.name) == "tea_table"]
    _move(tea, (0.15, -1.55, 0), changed)
    # A smaller rug remains fully within the room and outside the clear aisle.
    rug_objects = [obj for obj in objects if obj.name.startswith(("Rug_Oval", "Rug_Woven_Border"))]
    rug_matrix = (Matrix.Translation(Vector((1.65, -1.25, 0))) @
                  Matrix.Diagonal(Vector((1.05/1.32, 1.13/(1.32*1.35), 1, 1))) @
                  Matrix.Translation(Vector((-1.25, -0.35, 0))))
    _transform_group(rug_objects, rug_matrix, changed)
    rug = bpy.data.objects["Rug_Oval"]
    rug_dz = FLOOR_Z - _bottom(bpy, [rug])
    _move(rug_objects, (0, 0, rug_dz), changed)
    rug_top = _top(bpy, rug)
    tea_legs = [obj for obj in tea if obj.name.startswith("Tea_Table_Leg")]
    tea_dz = rug_top - _bottom(bpy, tea_legs)
    _move(tea, (0, 0, tea_dz), changed)
    table = bpy.data.objects["Tea_Table_Top"]
    table_top = _top(bpy, table)
    teapot = [obj for obj in tea if obj.name.startswith("Teapot_")]
    # Body is the support; the spout and handle may legitimately overhang it.
    pot_dz = table_top - _bottom(bpy, [bpy.data.objects["Teapot_Body"]])
    _move(teapot, (0, 0, pot_dz), changed)
    for index, suffix in enumerate(("", ".001")):
        saucer = bpy.data.objects.get("Tea_Saucer" + suffix)
        if saucer:
            _place_bottom(bpy, [saucer], table_top, changed)
            cup_names = ("V2_Interior_Hollow_Teacup_%02d" % index,
                         "V2_Interior_Tea_Surface_%02d" % index,
                         "V2_Interior_Cup_Handle_%02d" % index,
                         "V2_Interior_Cup_Gold_Rim_%02d" % index)
            cup = [bpy.data.objects[name] for name in cup_names if name in bpy.data.objects]
            cup_body = bpy.data.objects.get(cup_names[0])
            if cup_body:
                cup_dz = _top(bpy, saucer) - _bottom(bpy, [cup_body])
                _move(cup, (0, 0, cup_dz), changed)
    operations.append({"assembly": "tea_table_and_service", "center_xy_m": [1.65, -1.25],
                       "table_floor_contact_adjustment_m": round(tea_dz, 6),
                       "rug_radii_xy_m": [1.05, 1.13], "rug_bottom_m": FLOOR_Z,
                       "rug_top_m": round(rug_top, 6),
                       "tabletop_props": "Teapot body to tabletop; saucers to tabletop; hollow cups to saucers; all parts retained."})

    bpy.context.view_layer.update()
    after = diagnose(bpy)
    report = {
        "version": REPAIR_VERSION, "source_blend": bpy.data.filepath,
        "status": "applied_to_loaded_scene", "master_saved_by_module": False,
        "evidence_category": "空间推定：沿用影视风格家具，对当前工程的支撑、墙面留缝与行走净空作实际几何修补。",
        "preserved": ["V2 materials and all shader nodes", "ENV_Control and native state Actions",
                      "existing furniture forms and editable objects", "cameras and their keyframes",
                      "entry/window geometry owned by the root repair module"],
        "operations": operations, "moved_object_count": len(changed),
        "moved_objects": sorted(changed), "created_objects": created,
        "before": before, "after": after, "camera_rig_metadata": rig,
        "clearance_notes": [
            "The 1.2 m central aisle is measured against actual furniture surfaces from z=0.685 to 2.70 m, with the walkable floor at z=0.625 m.",
            "The existing interior camera centerline x=0 is retained; root updates entrance stair travel and the 1.60 m eye height.",
            "The room cavity must be cut through all root/trunk wood by the root's coordinated structure repair. Furniture is not rearranged around erroneous root intrusions.",
        ],
    }
    scene["V3_Interior_Layout_Repair"] = REPAIR_VERSION
    scene["V3_Interior_Clear_Aisle_Width_m"] = 1.2
    if report_path is None:
        report_path = Path(bpy.data.filepath).resolve().parent / "reports" / "v3" / "interior_layout_repair.json"
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    scene.frame_set(original_frame, subframe=original_subframe)
    return report


if __name__ == "__main__":
    import bpy
    result = apply(bpy)
    print("V3_INTERIOR_REPAIR " + json.dumps({key: result[key] for key in ("version", "status", "master_saved_by_module")}, ensure_ascii=False), flush=True)
