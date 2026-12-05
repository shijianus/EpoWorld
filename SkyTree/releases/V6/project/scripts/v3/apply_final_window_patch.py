"""Apply the observed final window placement correction and refresh GLB."""
import bpy,json,importlib.util,sys,time
from pathlib import Path
root=Path(bpy.data.filepath).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module
def save_report(name,data):
    value=json.dumps(data,ensure_ascii=False,indent=2)+'\n';(root/name).write_text(value)
    text=bpy.data.texts.get(name) or bpy.data.texts.new(name);text.clear();text.write(value)
patch=load('window_patch',root/'scripts/v3/repair_window_connections.py')
report=json.loads((root/'spatial_repairs_v3.json').read_text());report['windows']=patch.apply(bpy);save_report('spatial_repairs_v3.json',report)
s=bpy.context.scene;s.frame_set(1);s.camera=bpy.data.objects['FP_Start']
native=json.loads((root/'native_scene_v3.json').read_text());native.update(objects=len(s.objects),mesh_objects=sum(o.type=='MESH' for o in s.objects),mesh_instance_polygons=sum(len(o.data.polygons) for o in s.objects if o.type=='MESH'));save_report('native_scene_v3.json',native)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(root/'SkyTree_Master.blend'),compress=True)
print('FINAL_WINDOW_PATCH_SAVED',flush=True)
exporter=load('window_exporter',root/'scripts/finalize_export.py');exporter.CORE_COLLECTIONS=('TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS','PROPS_V2')
t=time.monotonic();ex,objects,stats=exporter.make_export_scene(s);bpy.context.window.scene=ex
for ob in objects:ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
p=root/'exports/SkyTree_Base.glb'
bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,use_visible=True,use_renderable=True,use_active_scene=True,export_apply=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT',export_normals=True,export_texcoords=True,export_yup=True,export_draco_mesh_compression_enable=False,export_gpu_instances=False)
stats.update(version='V3',file='exports/SkyTree_Base.glb',file_size_bytes=p.stat().st_size,state='Film_Base',state_frame=1,blender_version=bpy.app.version_string,export_seconds=round(time.monotonic()-t,3),source_native_fps=60,geometry_repair_report='spatial_repairs_v3.json')
(root/'export_stats_v3.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
print('FINAL_GLB_EXPORTED',p.stat().st_size,flush=True)
