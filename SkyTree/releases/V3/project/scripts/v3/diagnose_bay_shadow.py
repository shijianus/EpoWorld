"""One bounded shadow-off diagnostic of the saved V3 bay; never saves Master."""
import bpy, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(bpy.data.filepath).resolve().parent
out = root / 'reports' / 'v3'
out.mkdir(exist_ok=True, parents=True)
scene = bpy.context.scene
scene.frame_set(1)
scene.camera = bpy.data.objects['V3_Bay_Connections']
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 640
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False
scene.use_nodes = False
scene.display.render_aa = '5'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'SINGLE'
sh.single_color = (.59, .62, .61)
sh.show_shadows = False
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.show_specular_highlight = False
sh.background_type = 'VIEWPORT'
sh.background_color = (.12, .15, .17)
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
for name in ['ENV_SKY_WEATHER', 'SPECIAL_LIGHTS', 'REF']:
    collection = bpy.data.collections.get(name)
    if collection:
        collection.hide_render = True
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
parent = bpy.data.objects['Treehouse_Bay_03']
objects = [obj for obj in parent.children if obj.type in {'MESH', 'CURVE'} and not obj.hide_render]
objects.append(bpy.data.objects['SkyTree_MainTrunk_Hollow'])
surfaces = {}
for obj in objects:
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    if mesh:
        vertices = [ev.matrix_world @ v.co for v in mesh.vertices]
        polygons = [tuple(p.vertices) for p in mesh.polygons]
        surfaces[obj.name] = BVHTree.FromPolygons(vertices, polygons, epsilon=0)
    ev.to_mesh_clear()
camera_matrix = scene.camera.evaluated_get(dg).matrix_world
inverse_projection = scene.camera.calc_matrix_camera(dg, x=1280, y=720).inverted()
samples = []
for pixel in [(430,215), (378,232), (365,241), (409,279), (393,261)]:
    ndc = Vector((2*pixel[0]/1280-1, 1-2*pixel[1]/720, -1, 1))
    local = inverse_projection @ ndc
    local /= local.w
    point = camera_matrix @ Vector(local[:3])
    origin = camera_matrix.translation
    direction = (point-origin).normalized()
    hits = []
    for name, surface in surfaces.items():
        hit, normal, index, distance = surface.ray_cast(origin, direction, 100)
        if hit is not None:
            hits.append({'object':name, 'distance_m':distance, 'point_m':list(hit), 'face':index})
    hits.sort(key=lambda item:item['distance_m'])
    samples.append({'original_1280x720_pixel':pixel, 'surfaces_in_ray_order':hits[:4],
                    'first_second_surface_separation_m':hits[1]['distance_m']-hits[0]['distance_m'] if len(hits)>1 else None})
report = {'scope':'Only the bright fragments on bay 03 rear connector in the saved V3 neutral view.',
          'source':bpy.data.filepath, 'master_saved':False, 'shadow_off_only':True,
          'ray_samples':samples, 'left_bay_parent':parent.name,
          'comparison_resolution':[640,360], 'anti_aliasing':'5'}
(out/'bay_shadow_diagnostic.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('BAY_RAY_SAMPLES '+json.dumps(samples), flush=True)
scene.render.filepath = str(out/'bay_shadow_off.png')
bpy.ops.render.render(write_still=True)
print('BAY_SHADOW_OFF_RENDER '+scene.render.filepath, flush=True)
