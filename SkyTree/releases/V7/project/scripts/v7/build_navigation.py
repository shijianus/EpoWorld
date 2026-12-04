"""Produce V7's shared, simplified navigation data from a loaded Blender scene.

Entry point: build(bpy, package_root) -> navigation dict.
Writes runtime/navigation.json and reports/v7/navigation_build.json only.
Importing this module does not open Blender, run a build, or write any files.
The caller owns saving/exporting the Master. No scene object is modified.

Coordinates in the output are glTF Y-up: Blender (x, y, z) -> (x, z, -y).
The height field is a single supported walking surface, not a general physics
engine. Actual walkable geometry is sampled independently of visible LOD.
Obstacle surfaces are evaluated meshes, partitioned into 12 m spatial bins.
Closed-solid interiors use per-object horizontal ray parity, so the hollow
room is not replaced by a solid bounding cylinder. Mesh joints may overlap.

Requires Blender's bundled mathutils/BVHTree and Python standard library only.
No environment inspection, external package installation, render, reopen, or
validation session is performed by this module.
"""

from array import array
from collections import Counter, defaultdict, deque
import base64
import hashlib
import json
import math
from pathlib import Path
import sys
import time


GRID_MIN = -85.0
GRID_MAX = 85.0
CELL_SIZE = 0.25
HEIGHT_SCALE = 0.01
INVALID_HEIGHT = -32768
EYE_HEIGHT = 1.6
BODY_HEIGHT = 1.8
BODY_RADIUS = 0.26
STEP_HEIGHT = 0.30
WALK_SPEED = 2.2
MAX_SLOPE_DEGREES = 42.0
CHUNK_SIZE = 12.0
TOUR_FIRST = 5001
TOUR_LAST = 7400
TOUR_STRIDE = 15
TOUR_SECONDS = 40.0
LOOK_DISTANCE = 12.0
BODY_SAMPLES = (0.40, 0.95, 1.54)

GEOMETRY_TYPES = {"MESH", "CURVE", "SURFACE", "FONT", "META"}
GROUND_EXACT = {
    "Terrain_Main", "Road_Ring_Continuous", "Road_Approach",
    "Courtyard_Ring", "Courtyard_Entry", "V3_Entry_Connected_Landing",
    "V4_Entry_Finish_Threshold", "Interior_Foundation",
}
GROUND_PREFIXES = ("V3_Entry_Step_", "V4_Floor_Plank_", "V7_StoneFloor_", "V7_Entrance_Mat")
INTERIOR_LARGE_PREFIXES = (
    "Sofa_", "Tea_Table_", "Bookcase_", "Desk_", "Stool_",
    "V3_Interior_Sofa_Foot", "V4_Wall_", "V4_Wainscot_", "V4_Baseboard",
    "V4_Chair_Rail", "V4_Pilaster_", "V4_Shared_", "V4_Window_",
    "V4_Desk_Side_Apron", "V4_Entry_Interior_",
    "V7_Sofa_", "V7_CentralDesk_", "V7_GreenChair_", "V7_LeftDisplay_",
    "V7_Display_Collectible_", "V7_RightCabinet_", "V7_ScrollPot_",
)
PROP_PREFIXES = (
    "Courtyard_Picket_", "Courtyard_Fence_Rail", "Picket_Tip",
    "Farmhouse_", "Farm_Timber_Post", "Farm_Window_Frame",
    "V2_Garden_Bench_", "V2_Garden_Cart_", "V2_Garden_Mailbox_",
    "V2_Garden_Entrance_Hero_Pot", "V2_Garden_Door_",
    "V2_Garden_Window_Box", "V2_Garden_Basket_", "V2_Garden_Path_Lantern",
    "V2_Garden_Porch_Side_Lantern", "Rock_", "Boulder_", "Large_Rock_",
)
IGNORE_TOKENS = (
    "leaf", "leaves", "foliage", "grass", "flower", "petal", "pollen",
    "snow", "frost", "rain", "cloud", "mist", "moss", "fringe",
    "brass_pin", "brass_rivet", "wheel_spoke", "golden_fruit",
    "fruit_stem", "book_foil", "clock", "paper", "tea_saucer",
    "teapot", "curtain", "throw", "cushion", "soil",
)


def _gltf(v):
    return [round(float(v[0]), 6), round(float(v[2]), 6),
            round(-float(v[1]), 6)]


def _json_read(path):
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path, value, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False,
                      separators=(",", ":") if compact else None,
                      indent=None if compact else 2, allow_nan=False) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def _bounds(vertices):
    return ([min(v[a] for v in vertices) for a in range(3)],
            [max(v[a] for v in vertices) for a in range(3)])


def _gltf_bounds(bounds):
    low, high = bounds
    return {"min": [float(low[0]), float(low[2]), -float(high[1])],
            "max": [float(high[0]), float(high[2]), -float(low[1])]}


class _NavigationBuilder:
    def __init__(self, bpy, root, Vector, BVHTree):
        self.bpy = bpy
        self.root = Path(root).resolve()
        self.Vector = Vector
        self.BVHTree = BVHTree
        self.scene = bpy.context.scene
        self.depsgraph = None
        self.width = int(round((GRID_MAX - GRID_MIN) / CELL_SIZE)) + 1
        self.depth = self.width
        self.cell_count = self.width * self.depth
        self.half_diagonal = CELL_SIZE * math.sqrt(2.0) * 0.5
        self.clearance_distance = BODY_RADIUS + self.half_diagonal
        self.floor_vertices = []
        self.floor_faces = []
        self.surface_vertices = []
        self.surface_faces = []
        self.surface_bins = defaultdict(list)
        self.solid_bins = defaultdict(list)
        self.solids = []
        self.chunk_cache = {}
        self.floor_providers = []
        self.obstacle_providers = []
        self.excluded = Counter()
        self.stats = Counter()
        self.interior_bounds = None
        self.support_footprint_bounds = None
        self.route_record = _json_read(self.root / "reports/v7/camera_route_v7.json")
        self.interior_record = _json_read(self.root / "reports/v7/interior_v7.json")
        self.raw_heights = [None] * self.cell_count
        self.blocked = bytearray(self.cell_count)
        self.height_codes = array("h", [INVALID_HEIGHT]) * self.cell_count
        self.parity_directions = [
            Vector((1.0, 0.371389, 0.0)).normalized(),
            Vector((-0.413927, 1.0, 0.0)).normalized(),
            Vector((-0.831277, -0.555847, 0.0)).normalized(),
        ]

    def emit(self, phase, **details):
        print("V7_NAVIGATION " + json.dumps({"phase": phase, **details},
                                          ensure_ascii=False), flush=True)

    def world_bounds(self, obj):
        evaluated = obj.evaluated_get(self.depsgraph)
        matrix = evaluated.matrix_world
        return _bounds([matrix @ self.Vector(c) for c in evaluated.bound_box])

    def world_mesh(self, obj):
        evaluated = obj.evaluated_get(self.depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None:
            raise RuntimeError("Navigation cannot evaluate selected geometry: " + obj.name)
        try:
            mesh.calc_loop_triangles()
            matrix = evaluated.matrix_world.copy()
            vertices = [matrix @ v.co for v in mesh.vertices]
            triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
            return vertices, triangles
        finally:
            evaluated.to_mesh_clear()

    @staticmethod
    def collections(obj):
        return {c.name for c in obj.users_collection}

    @staticmethod
    def soft_vegetation_metadata(obj):
        """Ignore original V5 and added V7 leaf/grass batches as soft foliage."""
        if obj.get("v7_main_tree_leaf", False):
            return True
        for version in ("v7", "v6", "v5"):
            if obj.get(version + "_batch_kind") == "grass":
                return True
            if obj.get(version + "_leaf_count", 0):
                return True
            semantics = str(obj.get(version + "_semantics", "")).lower()
            if any(token in semantics for token in (
                    "static grass", "static frame-1 grass", "closed 3d leaves",
                    "solid leaves", "no wood faces")):
                return True
        return False

    def ground_reason(self, obj):
        if obj.type not in GEOMETRY_TYPES or obj.get("navigation_ignore", False):
            return None
        if "v7_walkable" in obj:
            return "explicit_v7_walkable" if bool(obj["v7_walkable"]) else None
        if obj.get("navigation_ground", False):
            return "explicit_navigation_ground"
        if obj.name in GROUND_EXACT or obj.name.startswith(GROUND_PREFIXES):
            return "named_actual_ground"
        if "TERRAIN_PATHS" in self.collections(obj) and obj.name.startswith("Road_"):
            return "actual_road_mesh"
        return None

    def obstacle_reason(self, obj, bounds):
        if obj.type not in GEOMETRY_TYPES or obj.get("navigation_ignore", False):
            return None
        if self.ground_reason(obj):
            return None
        # The V7 room builder explicitly tags both positive AND negative cases.
        # Furniture cushions, scroll pots and joinery may legitimately include
        # old ignore words; the authored semantic flag takes precedence.
        if "v7_obstacle" in obj:
            return "explicit_v7_obstacle" if bool(obj["v7_obstacle"]) else None
        if obj.get("navigation_obstacle", False):
            return "explicit_navigation_obstacle"
        if self.soft_vegetation_metadata(obj):
            return None
        name, lower = obj.name, obj.name.lower()
        if any(word in lower for word in IGNORE_TOKENS):
            return None
        low, high = bounds
        size = [high[a] - low[a] for a in range(3)]
        groups = self.collections(obj)
        if "TREE_STRUCTURE" in groups:
            return "main_wood_and_roots"
        if "TREEHOUSE" in groups:
            return "low_architecture_or_door"
        if "INTERIOR" in groups:
            if name.startswith(INTERIOR_LARGE_PREFIXES):
                return "interior_wall_or_furniture"
            if size[2] >= 0.20 and max(size[:2]) >= 0.45 and not lower.startswith("book_"):
                return "substantial_interior_solid"
            return None
        if name.endswith("_Trunk") or "_Trunk." in name:
            return "nearby_tree_trunk"
        if name.startswith(PROP_PREFIXES):
            return "fence_large_prop_or_building"
        if name.startswith("Ground_Pebble_") and max(size) >= 0.48 and size[2] >= 0.20:
            return "large_ground_stone"
        return None

    def outside_area(self, bounds, margin=0.0):
        low, high = bounds
        return (high[0] < GRID_MIN - margin or low[0] > GRID_MAX + margin or
                high[1] < -GRID_MAX - margin or low[1] > -GRID_MIN + margin)

    def chunk_key(self, x, blender_y):
        return (int(math.floor((x - GRID_MIN) / CHUNK_SIZE)),
                int(math.floor((-blender_y - GRID_MIN) / CHUNK_SIZE)))

    def chunks_for_bounds(self, bounds, margin=0.0):
        low, high = bounds
        x0 = max(GRID_MIN, low[0] - margin)
        x1 = min(GRID_MAX, high[0] + margin)
        z0 = max(GRID_MIN, -high[1] - margin)
        z1 = min(GRID_MAX, -low[1] + margin)
        if x0 > x1 or z0 > z1:
            return
        ix0 = int(math.floor((x0 - GRID_MIN) / CHUNK_SIZE))
        ix1 = int(math.floor((x1 - GRID_MIN) / CHUNK_SIZE))
        iz0 = int(math.floor((z0 - GRID_MIN) / CHUNK_SIZE))
        iz1 = int(math.floor((z1 - GRID_MIN) / CHUNK_SIZE))
        for iz in range(iz0, iz1 + 1):
            for ix in range(ix0, ix1 + 1):
                yield ix, iz

    def compact_bvh(self, vertices, faces):
        if not faces:
            return None
        mapping, compact_vertices, compact_faces = {}, [], []
        for face in faces:
            new_face = []
            for old in face:
                if old not in mapping:
                    mapping[old] = len(compact_vertices)
                    compact_vertices.append(vertices[old])
                new_face.append(mapping[old])
            compact_faces.append(tuple(new_face))
        return self.BVHTree.FromPolygons(compact_vertices, compact_faces,
                                        all_triangles=True, epsilon=0.0)

    def collect_ground(self, objects):
        support_points = []
        for obj in objects:
            reason = self.ground_reason(obj)
            if not reason:
                continue
            vertices, faces = self.world_mesh(obj)
            if not faces:
                continue
            offset = len(self.floor_vertices)
            self.floor_vertices.extend(vertices)
            self.floor_faces.extend(tuple(offset + v for v in face) for face in faces)
            bounds = _bounds(vertices)
            if ("INTERIOR" in self.collections(obj) or
                    obj.name == "V4_Entry_Finish_Threshold" or
                    obj.name.startswith(("V7_StoneFloor_", "V7_Entrance_Mat"))):
                support_points.extend(bounds)
            self.floor_providers.append({"name": obj.name, "reason": reason,
                                         "v7_role": str(obj.get("v7_role", "")),
                                         "triangles": len(faces),
                                         "bounds": _gltf_bounds(bounds)})
        if not self.floor_faces:
            raise RuntimeError("No actual Terrain_Main/road/entry/floor surfaces were selected.")
        if not any(x["name"] == "Terrain_Main" for x in self.floor_providers):
            raise RuntimeError("Terrain_Main is required as the actual outdoor navigation surface.")
        self.floor_bounds = _bounds(self.floor_vertices)
        if support_points:
            self.support_footprint_bounds = _bounds(support_points)
        self.ray_top = self.floor_bounds[1][2] + 4.0
        self.ray_length = self.ray_top - self.floor_bounds[0][2] + 4.0
        self.scan_low = self.floor_bounds[0][2] - 0.5
        self.scan_high = self.floor_bounds[1][2] + BODY_HEIGHT + self.clearance_distance
        self.floor_bvh = self.compact_bvh(self.floor_vertices, self.floor_faces)
        self.emit("ground_selected", objects=len(self.floor_providers),
                  triangles=len(self.floor_faces))

    def collect_obstacles(self, objects):
        interior_points = []
        for obj in objects:
            if obj.type not in GEOMETRY_TYPES:
                continue
            if self.soft_vegetation_metadata(obj) and not obj.get("v7_obstacle", False) and not obj.get("navigation_obstacle", False):
                self.excluded["original_v5_or_v7_grass_leaf_metadata"] += 1
                continue
            bounds = self.world_bounds(obj)
            if "INTERIOR" in self.collections(obj):
                interior_points.extend([bounds[0], bounds[1]])
            if self.outside_area(bounds, self.clearance_distance):
                self.excluded["outside_navigation_region"] += 1
                continue
            if bounds[0][2] > self.scan_high or bounds[1][2] < self.scan_low:
                self.excluded["outside_body_height_band"] += 1
                continue
            reason = self.obstacle_reason(obj, bounds)
            if not reason:
                self.excluded["ground_foliage_weather_or_small_decoration"] += 1
                continue
            vertices, source_faces = self.world_mesh(obj)
            faces = []
            for face in source_faces:
                heights = [vertices[v].z for v in face]
                if min(heights) <= self.scan_high and max(heights) >= self.scan_low:
                    faces.append(face)
            if not faces:
                continue
            # Retain complete horizontal sections for parity. Vertical clipping
            # selects whole triangles; it does not manufacture closing caps.
            local_bvh = self.compact_bvh(vertices, faces)
            solid_index = len(self.solids)
            solid_bounds = _bounds(vertices)
            sizes = [solid_bounds[1][a] - solid_bounds[0][a] for a in range(3)]
            solid = {"name": obj.name, "bvh": local_bvh, "bounds": solid_bounds,
                     "parity_needed": min(sizes) > 2.0 * BODY_RADIUS,
                     "ray_length": math.sqrt(sum(v * v for v in sizes)) + 4.0}
            self.solids.append(solid)
            for key in self.chunks_for_bounds(solid_bounds):
                self.solid_bins[key].append(solid_index)
            offset = len(self.surface_vertices)
            self.surface_vertices.extend(vertices)
            for face in faces:
                world_face = tuple(offset + v for v in face)
                index = len(self.surface_faces)
                self.surface_faces.append(world_face)
                triangle_bounds = _bounds([vertices[v] for v in face])
                for key in self.chunks_for_bounds(triangle_bounds, self.clearance_distance):
                    self.surface_bins[key].append(index)
            self.obstacle_providers.append({"name": obj.name, "reason": reason,
                                            "v7_role": str(obj.get("v7_role", "")),
                                            "triangles_in_body_band": len(faces),
                                            "bounds": _gltf_bounds(solid_bounds)})
        if interior_points:
            self.interior_bounds = _gltf_bounds(_bounds(interior_points))
        self.emit("obstacles_selected", objects=len(self.obstacle_providers),
                  triangles=len(self.surface_faces), chunks=len(self.surface_bins))

    def floor_at(self, x, y):
        hit = self.floor_bvh.ray_cast(self.Vector((x, y, self.ray_top)),
                                      self.Vector((0.0, 0.0, -1.0)), self.ray_length)
        if hit[0] is None:
            return None
        return float(hit[0].z), abs(float(hit[1].z))

    def supported_floor_at(self, x, y):
        result = self.floor_at(x, y)
        # Small support taps bridge actual V7 stone/grout and mat seams. Their
        # region is derived from actual selected room floor/threshold geometry;
        # no analytic .625 m floor, table surface or old plank plane is added.
        bounds = self.support_footprint_bounds
        near_room = bounds and (bounds[0][0]-.04 <= x <= bounds[1][0]+.04 and
                                bounds[0][1]-.04 <= y <= bounds[1][1]+.04)
        if near_room:
            for dx, dy in ((0.04, 0.0), (-0.04, 0.0), (0.0, 0.04), (0.0, -0.04)):
                candidate = self.floor_at(x + dx, y + dy)
                if candidate is not None and (result is None or candidate[0] > result[0]):
                    result = candidate
        return result

    def obstacle_chunk(self, key):
        if key not in self.chunk_cache:
            faces = [self.surface_faces[i] for i in self.surface_bins.get(key, ())]
            self.chunk_cache[key] = self.compact_bvh(self.surface_vertices, faces)
        return self.chunk_cache[key]

    def ray_parity(self, bvh, point, direction, maximum):
        epsilon = 0.0001
        cursor = point.copy()
        remaining = maximum
        hits = 0
        for _ in range(128):
            hit, normal, index, distance = bvh.ray_cast(cursor, direction, remaining)
            if hit is None:
                return bool(hits % 2)
            hits += 1
            advance = max(float(distance), 0.0) + epsilon
            cursor = hit + direction * epsilon
            remaining -= advance
            if remaining <= 0.0:
                return bool(hits % 2)
        self.stats["parity_iteration_limit"] += 1
        return True

    def inside_solid(self, solid, point):
        low, high = solid["bounds"]
        if not all(low[a] + 1e-6 < point[a] < high[a] - 1e-6 for a in range(3)):
            return False
        if not solid["parity_needed"]:
            return False
        self.stats["solid_parity_points"] += 1
        answers = [self.ray_parity(solid["bvh"], point, direction,
                                   solid["ray_length"])
                   for direction in self.parity_directions[:2]]
        if answers[0] == answers[1]:
            return answers[0]
        self.stats["parity_direction_disagreements"] += 1
        answers.append(self.ray_parity(solid["bvh"], point,
                                      self.parity_directions[2], solid["ray_length"]))
        return sum(answers) >= 2

    def occupied(self, x, y, floor, key):
        chunk = self.obstacle_chunk(key)
        points = [self.Vector((x, y, floor + h)) for h in BODY_SAMPLES]
        if chunk is not None:
            for point in points:
                self.stats["surface_nearest_queries"] += 1
                nearest = chunk.find_nearest(point, self.clearance_distance)
                if nearest[0] is not None:
                    # The radius is .26 m; the extra half cell diagonal covers
                    # nearest-cell lookup in the consumer conservatively. It is
                    # separately reported rather than silently changing radius.
                    return "surface_clearance"
        # A deep point inside a large solid can have no surface in this chunk.
        # Object-volume parity must therefore run independently of that cache.
        for index in self.solid_bins.get(key, ()):
            solid = self.solids[index]
            for point in points:
                if self.inside_solid(solid, point):
                    return "solid_interior"
        return None

    def sample_grid(self):
        slope_cosine = math.cos(math.radians(MAX_SLOPE_DEGREES))
        for iz in range(self.depth):
            gltf_z = GRID_MIN + iz * CELL_SIZE
            blender_y = -gltf_z
            for ix in range(self.width):
                x = GRID_MIN + ix * CELL_SIZE
                index = iz * self.width + ix
                sample = self.supported_floor_at(x, blender_y)
                if sample is None:
                    self.blocked[index] = 1
                    self.stats["no_ground_cells"] += 1
                    continue
                floor, normal_z = sample
                self.raw_heights[index] = floor
                quantized = int(round(floor / HEIGHT_SCALE))
                if quantized <= INVALID_HEIGHT or quantized > 32767:
                    self.blocked[index] = 1
                    self.raw_heights[index] = None
                    self.stats["height_out_of_range_cells"] += 1
                    continue
                self.height_codes[index] = quantized
                if normal_z < slope_cosine:
                    self.blocked[index] = 1
                    self.stats["steep_surface_cells"] += 1
                    continue
                cause = self.occupied(x, blender_y, floor,
                                      self.chunk_key(x, blender_y))
                if cause:
                    self.blocked[index] = 1
                    self.stats[cause + "_cells"] += 1
            if iz % 60 == 0 or iz == self.depth - 1:
                self.emit("heightfield_rows", completed=iz + 1, total=self.depth)

    def camera_sample(self, camera):
        evaluated = camera.evaluated_get(self.bpy.context.evaluated_depsgraph_get())
        matrix = evaluated.matrix_world
        position = matrix.translation.copy()
        direction = (matrix.to_3x3() @ self.Vector((0.0, 0.0, -1.0))).normalized()
        return {"position": _gltf(position),
                "target": _gltf(position + direction * LOOK_DISTANCE)}

    def connected_walking_region(self, start_camera):
        px, _, pz = start_camera["position"]
        candidates = []
        ix0 = int(round((px - GRID_MIN) / CELL_SIZE))
        iz0 = int(round((pz - GRID_MIN) / CELL_SIZE))
        for dz in range(-5, 6):
            for dx in range(-5, 6):
                ix, iz = ix0 + dx, iz0 + dz
                if 0 <= ix < self.width and 0 <= iz < self.depth:
                    index = iz * self.width + ix
                    if not self.blocked[index] and self.raw_heights[index] is not None:
                        candidates.append((dx * dx + dz * dz, index))
        if not candidates:
            raise RuntimeError("No supported unblocked start region near the actual FP_Start eye point.")
        seed = min(candidates)[1]
        visited = bytearray(self.cell_count)
        visited[seed] = 1
        queue = deque([seed])
        while queue:
            index = queue.popleft()
            x, z = index % self.width, index // self.width
            for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, nz = x + dx, z + dz
                if not (0 <= nx < self.width and 0 <= nz < self.depth):
                    continue
                other = nz * self.width + nx
                if visited[other] or self.blocked[other]:
                    continue
                if abs(self.raw_heights[other] - self.raw_heights[index]) > STEP_HEIGHT + 0.005:
                    continue
                visited[other] = 1
                queue.append(other)
        removed = 0
        for index in range(self.cell_count):
            if not self.blocked[index] and not visited[index]:
                self.blocked[index] = 1
                removed += 1
        self.stats["disconnected_cells_removed"] = removed
        self.stats["walkable_connected_cells"] = sum(visited)
        return {"seed_index": seed, "seed_grid": [seed % self.width, seed // self.width],
                "camera_not_relocated": True,
                "method": "Four-neighbour connected component with actual floor-height step limit; isolated enclosed pockets are not navigable."}

    def portals(self):
        portals, missing = [], []
        objects = self.bpy.data.objects
        actual_report = _json_read(self.root / "reports/v4/interior_refinement_v4.json")
        joint = actual_report.get("shared_entry_window_joint", {})
        threshold = objects.get("V4_Entry_Finish_Threshold")
        shared = objects.get("V4_Shared_Entry_Window00_Joinery")
        if threshold is not None and shared is not None and joint:
            tb = self.world_bounds(threshold)
            jb = self.world_bounds(shared)
            width = float(joint["door_clear_width_m"])
            height = float(joint["door_clear_height_m"])
            center = self.Vector(((tb[0][0] + tb[1][0]) * 0.5,
                                  jb[0][1], tb[1][2] + height * 0.5))
            portals.append({"id": "entry", "kind": "door", "shape": "arched",
                            "center": _gltf(center), "normal": [0.0, 0.0, 1.0],
                            "width": width, "height": height,
                            "traversable": True,
                            "source_objects": [threshold.name, shared.name],
                            "dimensions_source": "reports/v4/interior_refinement_v4.json:shared_entry_window_joint",
                            "portal_rectangle_is_conservative": True})
        else:
            missing.append("entry_actual_threshold_shared_joinery_or_dimensions")
        for i in range(4):
            name = "Window_Glazing_%d" % i
            obj = objects.get(name)
            if obj is None:
                missing.append(name)
                continue
            vertices, faces = self.world_mesh(obj)
            if not faces:
                missing.append(name + "_empty_geometry")
                continue
            low, high = _bounds(vertices)
            center = self.Vector([(low[a] + high[a]) * 0.5 for a in range(3)])
            radial = self.Vector((center.x, center.y, 0.0))
            if radial.length < 0.001:
                missing.append(name + "_unknown_outward_normal")
                continue
            radial.normalize()
            best_score, normal = -1.0, None
            for a, b, c in faces:
                cross = (vertices[b] - vertices[a]).cross(vertices[c] - vertices[a])
                area2 = cross.length
                if area2 < 1e-10:
                    continue
                candidate = cross / area2
                score = area2 * abs(candidate.dot(radial))
                if score > best_score:
                    best_score, normal = score, candidate
            if normal is None:
                missing.append(name + "_degenerate_geometry")
                continue
            if normal.dot(radial) < 0.0:
                normal = -normal
            tangent = self.Vector((0.0, 0.0, 1.0)).cross(normal).normalized()
            projected = [v.dot(tangent) for v in vertices]
            width = max(projected) - min(projected)
            height = high[2] - low[2]
            portals.append({"id": "window_%02d" % i, "kind": "window",
                            "shape": "round", "center": _gltf(center),
                            "normal": _gltf(normal), "width": round(width, 6),
                            "height": round(height, 6),
                            "radius": round(min(width, height) * 0.5, 6),
                            "traversable": False, "source_objects": [name],
                            "position_source": "Evaluated glazing geometry; largest radial-facing triangle normal."})
        return {"bounds": self.interior_bounds,
                "load_distance": 18.0, "unload_distance": 28.0,
                "portals": portals, "portal_count": len(portals),
                "portal_list_complete": not missing and len(portals) == 5,
                "occlusion_enabled": False,
                "occlusion_disabled_reason": "Portal positions are documented for streaming, but complete arbitrary-view portal occlusion is not established; use distance streaming only.",
                "missing_portal_sources": missing}

    def tour(self, camera):
        first = int(camera.get("walk_frame_start", TOUR_FIRST))
        last = int(camera.get("walk_frame_end", TOUR_LAST))
        if last <= first:
            raise RuntimeError("The actual FP_Start authored route has no positive frame range.")
        fps = float(self.scene.render.fps) / float(self.scene.render.fps_base)
        inclusive_seconds = (last-first+1)/fps
        frames = list(range(first, last + 1, TOUR_STRIDE))
        if frames[-1] != last:
            frames.append(last)
        points = []
        for index, frame in enumerate(frames):
            self.scene.frame_set(frame)
            point = self.camera_sample(camera)
            point["source_frame"] = frame
            point["t"] = round((frame - first)/(last - first)*inclusive_seconds, 6)
            points.append(point)
            if index % 40 == 0 or index == len(frames) - 1:
                self.emit("tour_samples", completed=index + 1, total=len(frames))
        return {"duration_seconds": inclusive_seconds, "points": points,
                "source_camera": camera.name, "source_frames": [first, last],
                "source_fps": fps, "source_endpoint_span_seconds": (last-first)/fps,
                "sample_stride_native_frames": TOUR_STRIDE,
                "target_distance_m": LOOK_DISTANCE,
                "authored_route_report": "reports/v7/camera_route_v7.json" if self.route_record else None,
                "method": "Actual evaluated camera world transforms including parents/constraints, sampled over the camera's authored frame range. The final endpoint is included; playback duration uses the inclusive frame count at saved FPS.",
                "scope_note": "Reproduces the authored V7 route through the central desk's right-hand lane. These camera samples are separate from player heightfield movement and are not a new route collision acceptance test."}

    def run(self):
        started = time.monotonic()
        old_frame, old_subframe = self.scene.frame_current, self.scene.frame_subframe
        try:
            self.scene.frame_set(1, subframe=0.0)
            self.depsgraph = self.bpy.context.evaluated_depsgraph_get()
            camera = self.bpy.data.objects.get("FP_Start")
            if camera is None or camera.type != "CAMERA":
                raise RuntimeError("FP_Start camera is required for actual start/tour export.")
            start = self.camera_sample(camera)
            start.update({"source_camera": camera.name, "source_frame": 1,
                          "target_distance_m": LOOK_DISTANCE,
                          "lens_mm": float(camera.data.lens)})
            objects = []
            for obj in self.scene.objects:
                if obj.type not in GEOMETRY_TYPES:
                    continue
                if obj.hide_render or obj.hide_viewport or obj.hide_get():
                    self.excluded["hidden_in_base_state"] += 1
                    continue
                objects.append(obj)
            self.collect_ground(objects)
            self.collect_obstacles(objects)
            self.sample_grid()
            connectivity = self.connected_walking_region(start)
            interior = self.portals()
            interior["authored_floor_z_m"] = self.interior_record.get("navigation_contract", {}).get("floor_z_m", .625)
            interior["floor_height_source"] = "Actual V7 stone, foundation, threshold and entry-mat meshes are sampled; authored_floor_z_m is descriptive, not a forced floor override."
            tour = self.tour(camera)
            heights = array("h", self.height_codes)
            if sys.byteorder != "little":
                heights.byteswap()
            navigation = {
                "version": "V7", "schema_version": "1.0", "enabled": True,
                "units": "meters", "up_axis": "Y",
                "coordinate_transform": "Blender(x,y,z)->glTF(x,z,-y)",
                "eye_height": EYE_HEIGHT, "body_height": BODY_HEIGHT,
                "radius": BODY_RADIUS, "step_height": STEP_HEIGHT,
                "walk_speed": WALK_SPEED, "run_multiplier": 1.45,
                "max_slope_degrees": MAX_SLOPE_DEGREES,
                "start_camera": start,
                "world_bounds": {"min": [GRID_MIN, self.floor_bounds[0][2] - BODY_HEIGHT, GRID_MIN],
                                 "max": [GRID_MAX, 60.0, GRID_MAX]},
                "height_grid": {
                    "origin": [GRID_MIN, GRID_MIN], "cell_size": CELL_SIZE,
                    "width": self.width, "depth": self.depth,
                    "height_scale": HEIGHT_SCALE,
                    "heights_i16_base64": base64.b64encode(heights.tobytes()).decode("ascii"),
                    "blocked_u8_base64": base64.b64encode(self.blocked).decode("ascii"),
                    "invalid_height": INVALID_HEIGHT,
                    "blocked_expansion_radius": BODY_RADIUS,
                    "height_endianness": "little", "row_order": "z_index*width+x_index",
                    "samples_are_grid_nodes": True, "blocked_lookup": "nearest_grid_node",
                    "blocked_already_includes_character_radius": True,
                    "cell_coverage_margin": round(self.half_diagonal, 8),
                    "clearance_query_distance": round(self.clearance_distance, 8),
                    "clearance_sample_heights": list(BODY_SAMPLES),
                    "cell_coverage_note": "Additional half-cell diagonal makes nearest-cell occupancy conservative. Do not inflate this mask again in the viewer.",
                    "outside_extent_blocks_walking": True,
                },
                "floors": [], "colliders": [],
                "collision_mode": "preexpanded_heightfield_occupancy",
                "interior": interior, "tour": tour,
                "viewpoints": {
                    "overview": {"target": [0.0, 13.0, 0.0], "distance": 78.0, "yaw": 0.0, "pitch": 0.2},
                    "entry": {"target": [0.0, 2.0, 5.75], "distance": 12.0, "yaw": 0.0, "pitch": 0.05},
                    "courtyard": {"target": [-4.0, 1.5, 14.0], "distance": 13.0, "yaw": -0.6, "pitch": 0.18},
                },
                "scope_note": "Conservative single-heightfield navigation from selected actual geometry; not a general rigid-body engine or a claim of globally exact Blender collision.",
            }
            limitations = [
                "One supported ground height per XZ sample; stacked upper-floor traversal, jumping, crouching and moving rigid bodies are not modeled.",
                f"A {CELL_SIZE:g} m grid, centimetre height quantization and finite body samples simplify collision; conservative cell coverage can narrow passages, especially the entrance and interior circulation.",
                "Obstacle radius 0.26 m is already included. The separate half-cell-diagonal margin covers nearest-node lookup and must not be added again by the viewer.",
                "Ground selection follows explicit V7 walkable flags and retained terrain/stairs. Four-centimetre support taps bridge actual stone/grout and mat seams inside the derived room/threshold region; no analytic room plane is added.",
                "Point-in-solid uses per-object horizontal ray parity; it assumes meaningful closed solid boundaries. Open/nonmanifold art may remain approximate.",
                "Soft V5/V7 foliage, grass, snow/rain and objects explicitly marked v7_obstacle=false are not barriers. Explicit V7 obstacle=true takes priority over legacy name-based small-decoration exclusions.",
                "The room is not filled as a solid cylinder. Actual lining and hollow main wood surfaces define its boundary; doorway holes remain geometry-derived.",
                "Portals are located from actual geometry/report dimensions but portal occlusion is disabled; interior streaming uses distance only.",
                "Guided points reproduce the saved V7 camera route at frames5001–7400 and the right-hand x=1.55m interior lane. They are separate from player heightfield movement and do not establish arbitrary-view zero collision.",
                "Changing architecture, furniture or floor positions requires rebuilding this data; quality-tier visual LOD does not change the shared navigation skeleton.",
                "No independent render, reopen, acceptance test or device performance benchmark is performed by this builder.",
            ]
            navigation["limitations"] = limitations
            source_path = Path(self.bpy.data.filepath) if self.bpy.data.filepath else None
            source_sha = None
            if source_path and source_path.is_file():
                digest = hashlib.sha256()
                with source_path.open("rb") as stream:
                    for block in iter(lambda: stream.read(4*1024*1024), b""):
                        digest.update(block)
                source_sha = digest.hexdigest()
            report = {
                "version": "V7", "status": "built_from_loaded_scene",
                "module": "scripts/v7/build_navigation.py",
                "source_scene": self.scene.name,
                "source_blend_path": self.bpy.data.filepath,
                "source_master_sha256": source_sha,
                "source_geometry_state": "Actual loaded evaluated geometry at frame1; the caller owns saving the Master.",
                "viewer_contract": "viewer/contract_v7.json",
                "contract_extension": "Existing compact Y-up height_grid schema, 0.25m cells and 681x681 nodes; body radius0.26m and unload distance28m remain shared by all visual quality tiers.",
                "selection_policy": "V7 walkable/obstacle booleans, including explicit false, take precedence. Unmarked retained terrain, stairs, hollow walls, roots and large exterior props retain the previous geometry-derived classification.",
                "authored_route": {
                    "source_report": "reports/v7/camera_route_v7.json" if self.route_record else None,
                    "basis": self.route_record.get("route_basis"),
                    "source_report_frames": self.route_record.get("frames"),
                    "sampled_actual_frames": tour["source_frames"],
                    "indoor_lane_x_m": self.route_record.get("indoor_lane_x_m", 1.55),
                    "interior_floor_z_m": interior["authored_floor_z_m"],
                    "interior_eye_z_m": self.route_record.get("interior_eye_z_m", 2.225),
                    "segments": self.route_record.get("segments", []),
                    "stops": self.route_record.get("stops", []),
                    "scope": "Describes the actual authored route; runtime tour points come from the loaded camera transforms, not synthetic waypoints or a collision-free guarantee.",
                },
                "support_footprint_bounds": _gltf_bounds(self.support_footprint_bounds) if self.support_footprint_bounds else None,
                "grid": {"origin": [GRID_MIN, GRID_MIN], "cell_size": CELL_SIZE,
                         "width": self.width, "depth": self.depth,
                         "height_scale": HEIGHT_SCALE, "invalid_height": INVALID_HEIGHT,
                         "blocked_expansion_radius": BODY_RADIUS,
                         "cell_coverage_margin": self.half_diagonal,
                         "body_sample_heights": list(BODY_SAMPLES),
                         "finite_height_cells": sum(x != INVALID_HEIGHT for x in self.height_codes),
                         "blocked_cells": sum(self.blocked),
                         "walkable_cells": self.cell_count - sum(self.blocked)},
                "ground_sources": self.floor_providers,
                "obstacle_sources": self.obstacle_providers,
                "excluded_object_reason_counts": dict(self.excluded),
                "spatial_index": {"chunk_size_m": CHUNK_SIZE,
                                  "nonempty_obstacle_chunks": len(self.surface_bins),
                                  "actual_chunk_bvhs": sum(v is not None for v in self.chunk_cache.values()),
                                  "ground_triangles": len(self.floor_faces),
                                  "obstacle_triangles_in_body_band": len(self.surface_faces)},
                "construction_counts": dict(self.stats), "connectivity": connectivity,
                "start_camera": start,
                "tour": {k: v for k, v in tour.items() if k != "points"},
                "tour_sample_count": len(tour["points"]), "interior": interior,
                "parameters": {"eye_height": EYE_HEIGHT, "body_height": BODY_HEIGHT,
                               "radius": BODY_RADIUS, "step_height": STEP_HEIGHT,
                               "walk_speed": WALK_SPEED, "max_slope_degrees": MAX_SLOPE_DEGREES},
                "navigation_file": "runtime/navigation.json",
                "master_saved": False, "scene_geometry_modified": False,
                "independent_tests_run": False, "limitations": limitations,
                "production_seconds": round(time.monotonic() - started, 3),
            }
            path = self.root / "runtime/navigation.json"
            _write_json(path, navigation, compact=True)
            report["navigation_file_bytes"] = path.stat().st_size
            _write_json(self.root / "reports/v7/navigation_build.json", report)
            self.emit("complete", seconds=report["production_seconds"],
                      walkable_cells=report["grid"]["walkable_cells"],
                      bytes=report["navigation_file_bytes"])
            return navigation
        finally:
            self.scene.frame_set(old_frame, subframe=old_subframe)


def build(bpy, root):
    """Build and return the navigation object; the caller must load the scene."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    return _NavigationBuilder(bpy, root, Vector, BVHTree).run()
