"""Apply V4 to the recovered V3 Master, save the native model, export GLB.

blender -b checkpoints/05b_V3_Before_V4.blend -t 6 -P scripts/v4/integrate_refinement.py
This is actual production. No external asset, add-on or online runtime needed.
"""
import bpy,json,sys,time,resource
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts/v4'));sys.path.insert(0,str(ROOT/'scripts'))
import refine_canopy,refine_branch_tips,refine_treehouse,refine_interior
started=time.monotonic();scene=bpy.context.scene;scene.frame_set(1)
if scene.get('V4_Refinement_Applied'):raise RuntimeError('V4 already applied. Rebuild from checkpoint05b, not on top of itself.')
report={'version':'V4','blender_version':bpy.app.version_string,'source_checkpoint':'checkpoints/05b_V3_Before_V4.blend','focus':'Credible canopy growth, readable treehouse construction, coherent interior layers and furniture use.','materials_color_grade_changed':False,'intended_contacts':['Tree anchor pins enter living wood.','Beam joints, floor bearings and trim laps are intentional.','Normal foliage occlusion remains part of a full 3D canopy.'],'limitations':['This is an authored stylized reconstruction with design extensions, not an official floor plan.','No universal collision-free claim is made for every object pair.','Upper viewing alcoves are closed at the back; continuous upper-floor circulation is not modelled.','Walk/Fly is viewport navigation, not a game collision controller.','依据剧情线索重建，具体灯光细节待原片核验。']}
for label,module in [('canopy',refine_canopy),('branch_tips',refine_branch_tips),('treehouse',refine_treehouse),('interior',refine_interior)]:
    t=time.monotonic();print('V4_APPLY',label,flush=True)
    try:r=module.apply(bpy,report_path=ROOT/'reports/v4/interior_refinement.json') if label=='interior' else module.apply(bpy)
    except TypeError as e:
        if 'positional argument' not in str(e):raise
        r=module.apply()
    r['production_seconds']=round(time.monotonic()-t,3);report[label]=r
    (ROOT/'reports/v4'/('%s_refinement_v4.json'%label)).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print('V4_DONE',label,r['production_seconds'],flush=True)
def camera(name,location,target,lens):
    ob=bpy.data.objects.get(name)
    if not ob:
        ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));bpy.data.collections['CAMERAS'].objects.link(ob)
    ob.location=location;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.lens=lens;ob.data.sensor_width=36;ob.data.clip_end=1000
    ob['purpose']='V4 authored presentation camera; actual model view'
    return ob
camera('V4_Overview',(46,-88,37),(0,0,16.5),42)
camera('V4_FirstPerson_Approach',(0,-49,.248),(0,0,17),28.25)
camera('V4_UnderCanopy',(7.8,-15.6,1.241),(0,0,19),22)
camera('V4_House_Detail',(11,-15,9.5),(4,-2,7.6),40)
camera('V4_Interior',(0,-2.95,2.225),(-.4,.8,2.20),21)
camera('V4_Interior_Detail',(1.45,-1.6,1.95),(-1.45,.6,1.38),28)
camera('V4_Structure_Rear',(-42,80,35),(0,0,16.5),43)
camera('V4_Entry',(5.5,-13.8,1.332),(0,-4.4,2.9),32)
camera('V4_Crown_Detail',(20,-30,24),(0,0,25),42)
scene['V4_Refinement_Applied']=True;scene['SkyTree_Release']='V4 · Living Canopy / Joined Timber / Coherent Interior'
scene['production_evidence']='spatial_repairs_v4.json; reports/v4; actual final renders in previews_v4'
scene.render.engine='BLENDER_EEVEE_NEXT';scene.render.resolution_x=7680;scene.render.resolution_y=4320;scene.render.resolution_percentage=100;scene.render.fps=60;scene.render.fps_base=1
scene.camera=bpy.data.objects['FP_Start'];scene.frame_set(1)
scene['8K_60fps_note']='8K is the saved output size and 60 fps the native timeline rate; no proven real-time 8K60 hardware performance claim.'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.clip_end=1000;area.spaces.active.shading.type='MATERIAL'
            area.spaces.active.region_3d.view_perspective='CAMERA'
report['production_seconds']=round(time.monotonic()-started,3)
(ROOT/'spatial_repairs_v4.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
meshobjs=[o for o in scene.objects if o.type=='MESH']
native={'version':'V4','blender_version':bpy.app.version_string,'fps':60,'render_engine':scene.render.engine,'saved_dimensions':[7680,4320],'default_frame':1,'default_camera':scene.camera.name,'objects':len(scene.objects),'mesh_objects':len(meshobjs),'mesh_instance_polygons':sum(len(o.data.polygons) for o in meshobjs),'unique_mesh_polygons':sum(len(m.polygons) for m in {o.data for o in meshobjs}),'collections':{c.name:len(c.all_objects) for c in bpy.data.collections if c.name in ['TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS','PROPS_V2','CAMERAS','CONTROLS','ENV_SKY_WEATHER','SPECIAL_LIGHTS']},'environment_parameters':dict(bpy.data.objects['ENV_Control'].items()),'walk_frames':[5001,7400],'walk_seconds':40,'runtime_peak_rss_mib':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),'performance_scope':'Actual model-production counts and process peak memory; no real-time FPS benchmark.'}
(ROOT/'native_scene_v4.json').write_text(json.dumps(native,ensure_ascii=False,indent=2,default=str)+'\n')
for path in [ROOT/'spatial_repairs_v4.json',ROOT/'native_scene_v4.json',ROOT/'references/METHOD_RESEARCH_V4.md']:
    txt=bpy.data.texts.get(path.name) or bpy.data.texts.new(path.name);txt.clear();txt.write(path.read_text())
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V4_MASTER_SAVED',flush=True)
# The compatible export is an in-memory copy. Native control nodes and model
# editing structure above remain untouched in the saved Master.
import finalize_export
finalize_export.CORE_COLLECTIONS=('TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS','PROPS_V2')
t=time.monotonic();es,objects,stats=finalize_export.make_export_scene(scene);bpy.context.window.scene=es
bpy.ops.object.select_all(action='DESELECT')
for ob in objects:ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
path=ROOT/'exports/SkyTree_Base.glb'
bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,use_visible=True,use_renderable=True,use_active_scene=True,export_apply=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT',export_normals=True,export_texcoords=True,export_yup=True,export_draco_mesh_compression_enable=False,export_gpu_instances=False)
stats.update({'version':'V4','file':'exports/SkyTree_Base.glb','file_size_bytes':path.stat().st_size,'state':'Film_Base','state_frame':1,'blender_version':bpy.app.version_string,'export_seconds':round(time.monotonic()-t,3),'source_native_fps':60,'source':'SkyTree_Master.blend','performance_scope':'Actual export production; no GLB reimport or reopen acceptance stage.'})
(ROOT/'export_stats_v4.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
print('V4_EXPORT_FINISHED',json.dumps(stats,ensure_ascii=False),flush=True)
