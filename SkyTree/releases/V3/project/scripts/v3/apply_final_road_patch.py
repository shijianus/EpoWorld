"""Apply only the final road-junction repair, save Master, and refresh GLB.

Run from the package directory:
  blender -b SkyTree_Master.blend -t 6 -P scripts/v3/apply_final_road_patch.py
Build-only dependencies: Python 3.12, Shapely 2.1.2, NumPy 2.5.5.
Install: python3 -m pip install shapely==2.1.2 numpy==2.5.5
Exact GEOS version is recorded in the repair report. Saved meshes are native.
No render or separate reopen/import gate is included.
"""
import bpy
import importlib.util
import json
import sys
import time
from pathlib import Path

root = Path(bpy.data.filepath).resolve().parent

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def save_report(name, data):
    value = json.dumps(data, ensure_ascii=False, indent=2)+'\n'
    (root/name).write_text(value)
    text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    text.clear(); text.write(value)

patch = load('final_road_patch', root/'scripts/v3/repair_road_junction.py')
report = json.loads((root/'spatial_repairs_v3.json').read_text())
t = time.monotonic()
report['road_junction'] = patch.apply(bpy)
surface_patch = load('final_road_surface_patch', root/'scripts/v3/repair_road_surface_normals.py')
report['road_junction'] = surface_patch.attach_to_junction_report(bpy, report['road_junction'])
report['road_junction']['production_seconds'] = round(time.monotonic()-t, 3)
save_report('spatial_repairs_v3.json', report)
scene = bpy.context.scene
scene.frame_set(1)
scene.camera = bpy.data.objects['FP_Start']
native = json.loads((root/'native_scene_v3.json').read_text())
native.update(objects=len(scene.objects),
              mesh_objects=sum(o.type == 'MESH' for o in scene.objects),
              mesh_instance_polygons=sum(len(o.data.polygons) for o in scene.objects if o.type == 'MESH'))
save_report('native_scene_v3.json', native)
for name in ('repair_road_junction.py', 'repair_road_surface_normals.py', 'apply_final_road_patch.py', 'integrate_spatial_repair.py'):
    text = bpy.data.texts.get('V3_'+name) or bpy.data.texts.new('V3_'+name)
    text.clear(); text.write((root/'scripts/v3'/name).read_text())
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'SkyTree_Master.blend'), compress=True)
print('FINAL_ROAD_PATCH_SAVED', flush=True)

exporter = load('final_road_exporter', root/'scripts/finalize_export.py')
exporter.CORE_COLLECTIONS = ('TREE_STRUCTURE', 'TREE_FOLIAGE', 'TREEHOUSE', 'INTERIOR', 'TERRAIN_PATHS', 'PROPS', 'PROPS_V2')
t = time.monotonic()
export_scene, objects, stats = exporter.make_export_scene(scene)
bpy.context.window.scene = export_scene
for obj in objects:
    obj.select_set(True)
if objects:
    bpy.context.view_layer.objects.active = objects[0]
destination = root/'exports/SkyTree_Base.glb'
bpy.ops.export_scene.gltf(filepath=str(destination), export_format='GLB', use_selection=True,
                         use_visible=True, use_renderable=True, use_active_scene=True,
                         export_apply=True, export_animations=False, export_cameras=False,
                         export_lights=False, export_materials='EXPORT', export_normals=True,
                         export_texcoords=True, export_yup=True,
                         export_draco_mesh_compression_enable=False, export_gpu_instances=False)
stats.update(version='V3', file='exports/SkyTree_Base.glb', file_size_bytes=destination.stat().st_size,
             state='Film_Base', state_frame=1, blender_version=bpy.app.version_string,
             export_seconds=round(time.monotonic()-t, 3), source_native_fps=60,
             geometry_repair_report='spatial_repairs_v3.json')
(root/'export_stats_v3.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2)+'\n')
print('FINAL_ROAD_GLB_EXPORTED', destination.stat().st_size, flush=True)
