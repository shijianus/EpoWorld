"""Apply the actual V3 structural/layout repairs, save Master, and export GLB.

Run: blender -b SkyTree_Master.blend -t 6 -P scripts/v3/integrate_spatial_repair.py
No environment preflight, separate reopen/reimport gate or cosmetic grading.
"""
import bpy,json,math,sys,time,importlib.util
from pathlib import Path
from mathutils import Vector

ROOT=Path(bpy.data.filepath).resolve().parent
HERE=Path(__file__).resolve().parent
started=time.monotonic()

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module
def record(name,data):
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    text=bpy.data.texts.get(name) or bpy.data.texts.new(name);text.clear();text.write(json.dumps(data,ensure_ascii=False,indent=2))
def emit(label,**data):print(json.dumps({'stage':label,**data},ensure_ascii=False),flush=True)

scene=bpy.context.scene
if scene.get('V3_Spatial_Repairs_Applied'):
    raise RuntimeError('V3 already applied. Use checkpoint05 for a fresh structural rebuild; do not duplicate repairs.')
scene.frame_set(1)
report={'version':'V3','source_checkpoint':'checkpoints/05_V2_Before_Spatial_Repair.blend',
        'blender_version':bpy.app.version_string,'materials_changed':False,
        'scope':'Actual geometry contacts, structural connections, clear circulation and supported placements.',
        'limitations':['Upper bays are completed hollow viewing-alcove shells with structural supports; this is not an official interior plan or a new continuous upper-floor circulation system.',
                       'Walk/Fly remains viewport navigation; no game character collision controller is claimed.',
                       'Normal plant-leaf overlap, buried root contact, timber joints and deliberate supporting contacts are retained. Targeted repairs do not claim that every pair of surfaces in the full scene is mathematically disjoint.',
                       '依据剧情线索重建，具体灯光细节待原片核验。']}
for label,filename in [('structural','repair_structure.py'),('foliage','repair_foliage_layout.py'),('interior','repair_interior_layout.py'),('ground','repair_ground_layout.py'),('windows','repair_window_connections.py'),('road_junction','repair_road_junction.py')]:
    emit('applying_'+label);module=load('v3_'+label,HERE/filename);t=time.monotonic()
    report[label]=module.apply(bpy)
    if label=='road_junction':
        surface_patch=load('v3_road_surface',HERE/'repair_road_surface_normals.py')
        report[label]=surface_patch.attach_to_junction_report(bpy,report[label])
    report[label]['production_seconds']=round(time.monotonic()-t,3)
    record('spatial_repairs_v3.json',report);emit('completed_'+label,seconds=report[label]['production_seconds'])

# Replace the old diagonal shortcut across the buttress roots by a route
# following the actual cleared ring road, then the central entrance lane.
fp=bpy.data.objects['FP_Start'];scene.frame_set(1);original_loc=fp.location.copy();original_rot=fp.rotation_euler.copy()
route=load('v3_camera_author',ROOT/'scripts/final_camera_route.py')
route.START=5001;route.END=7400;route.FPS=60;route.HOLD_FRAMES=48
start_xy=(float(original_loc.x),float(original_loc.y))
route.POINTS=[
    (start_xy,(0,0,14.2)),((0,-24),(0,0,20)),((0,-15),(0,0,13)),
    ((0,-11.1),(0,0,9)),((4.248,-10.255),(0,0,7)),((7.849,-7.849),(0,0,8)),
    ((4.248,-10.255),(0,-3,4)),((0,-11.1),(0,-4.5,3.1)),
    ((0,-7.8),(0,-3,2.8)),((0,-5.5),(0,1,2.5)),((0,-2.8),(-1.4,.6,1.8)),
    ((0,-.9),(0,2.7,2.2)),((0,-2.6),(0,-8,2.1)),((0,-5.5),(0,-12,2.1)),((0,-10),(0,-30,4.0))]
route.HOLD_INDICES={1:'树冠观景停留',11:'室内停留与转身'}
def eye_z(x,y):
    if abs(x)<1.6 and y>=-6.05:return 2.225
    if abs(x)<2.2 and -8.1<=y<-6.05:
        points=[(-8.1,route.ground_h(x,-8.1)),(-7.55,.10),(-7.0,.275),(-6.56,.45),(-6.20,.625),(-6.05,.625)]
        for (ya,za),(yb,zb) in zip(points,points[1:]):
            if ya<=y<=yb:return 1.6+za+(zb-za)*(y-ya)/(yb-ya)
    return route.ground_h(x,y)+1.6
route.eye_z=eye_z
samples,arrivals,route_meta=route.author_samples()
# author_samples' historical special-case is only a camera look easing; all
# new world positions remain on the explicit supported path above.
action=fp.animation_data.action
for data_path in ('location','rotation_euler'):
    for axis in range(3):
        fc=next((c for c in action.fcurves if c.data_path==data_path and c.array_index==axis),None)
        if fc is None:fc=action.fcurves.new(data_path,index=axis)
        keep=[(float(k.co.x),float(k.co.y)) for k in fc.keyframe_points if k.co.x<5001 or k.co.x>7400]
        values=[]
        for frame,x,y,z,yaw,pitch in samples:
            value=(x,y,z)[axis] if data_path=='location' else (math.pi*.5+pitch,0,yaw-math.pi*.5)[axis]
            values.append((float(frame),float(value)))
        all_values=sorted(dict(keep+values).items())
        fc.keyframe_points.clear();fc.keyframe_points.add(len(all_values));fc.keyframe_points.foreach_set('co',[v for pair in all_values for v in pair])
        for key in fc.keyframe_points:key.interpolation='LINEAR'
        fc.update()
fp.rotation_mode='XYZ';fp['walk_frame_start']=5001;fp['walk_frame_end']=7400
env=bpy.data.objects['ENV_Control'];env_action=env.animation_data.action
for fc in env_action.fcurves:
    if fc.data_path.startswith('["'):
        base=fc.evaluate(5001)
        if not any(abs(k.co.x-7400)<.01 for k in fc.keyframe_points):fc.keyframe_points.insert(7400,base)
        for key in fc.keyframe_points:
            if 5001<=key.co.x<=7400:key.interpolation='LINEAR'
        fc.update()
for marker in list(scene.timeline_markers):
    if marker.name.startswith('WALK'):scene.timeline_markers.remove(marker)
for name,index in [('WALK_Start',0),('WALK_Canopy_View',1),('WALK_Clear_Ring_Path',5),('WALK_Entry',8),('WALK_Main_Interior',11),('WALK_Return_Courtyard',14)]:
    scene.timeline_markers.new(name,frame=arrivals[index])
scene.timeline_markers.new('WALK_End',frame=7400)
scene.frame_set(1);fp.location=original_loc;fp.rotation_euler=original_rot
route_meta.update({'frames':[5001,7400],'fps':60,'duration_seconds':40.0,'camera':'FP_Start','eye_height_default_m':1.6,
    'inside_eye_z_m':2.225,'clear_interior_lane_width_m':1.2,
    'note':'40秒路线按各段水平距离分配移动时长；树冠与室内各停留0.8秒。沿已清出的环路到入口，经四级台阶进入中央净通道并返回。视向采用最短角yaw与pitch插值，Euler Y固定0。Walk/Fly不是游戏角色碰撞控制器。',
    'source_script':'scripts/v3/integrate_spatial_repair.py',
    'route_change':'Uses the cleared courtyard ring instead of the old diagonal shortcut across raised roots. Four new steps and the connected threshold guide the approach height.'})
report['camera_route']=route_meta

def camera(name,loc,target,lens=40,ortho=None):
    obj=bpy.data.objects.get(name)
    if obj is None:
        data=bpy.data.cameras.new(name);obj=bpy.data.objects.new(name,data);bpy.data.collections['CAMERAS'].objects.link(obj)
    obj.location=loc;obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler();obj.data.lens=lens
    obj.data.clip_start=.05;obj.data.clip_end=1000
    if ortho:obj.data.type='ORTHO';obj.data.ortho_scale=ortho
    return obj
camera('V3_Structure_Front',(40,-73,30),(0,0,16.5),43)
camera('V3_Structure_Rear',(-42,72,30),(0,0,16.5),43)
camera('V3_Bay_Connections',(18,-28,12),(0,0,8.8),50)
camera('V3_Entry_Connection',(6.8,-13.7,3.1),(0,-4.4,2.4),43)
camera('V3_Interior_Clear_Path',(0,-3.0,2.225),(1.0,1.8,1.7),20)
camera('V3_Courtyard_Circulation',(18,-28,17),(0,-8,0.8),43)
camera('V3_Crown_Underside',(0,-16,3.2),(0,0,24),21)
scene.frame_set(1);scene.camera=fp;scene.render.fps=60;scene.render.fps_base=1
scene['V3_Spatial_Repairs_Applied']=True;scene['V3_scope']='Structure, placement, physical supports, clear paths. Existing color design retained.'
scene['camera_route_revision']='V3_clear_ring_road_40s_60fps';scene['finalized_walk_seconds']=40.0
scene['V3_rendering_note']='8K configuration and 60fps timeline are retained; delivered V3 preview specifications are recorded separately.'
env['native_preset_usage']='选择ENV_Control，在Action Editor下拉框选择ENV_PRESET__状态名，播放5001–7400；返回ENV_Timeline_All_States并跳到帧1恢复默认。'
report['production_seconds']=round(time.monotonic()-started,3)
record('spatial_repairs_v3.json',report)
native={'version':'V3','blender_version':bpy.app.version_string,'fps':60,'render_engine':scene.render.engine,
    'saved_frame':1,'saved_camera':'FP_Start','saved_resolution':[scene.render.resolution_x,scene.render.resolution_y],
    'objects':len(scene.objects),'mesh_objects':sum(o.type=='MESH' for o in scene.objects),
    'mesh_instance_polygons':sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH'),
    'preset_frames':dict(zip(['Film_Base','Spring_Morning','Summer_Day','Autumn_Sunset','Winter_Snow','Clear_Night','Cloudy_Day','Mist_Morning','Rain_After','Film_LightsOn'],[1,101,201,301,401,501,601,701,801,901])),
    'timeline':{'first_person_walk':route_meta,'day_night':[2501,3101],'seasons':[3251,3851],'special_lights':[4001,4601],'rain_to_after':[7501,8101]},
    'parameters':{k:env[k] for k in env.keys() if isinstance(env[k],(int,float,str))},
    'markers':[{'name':m.name,'frame':m.frame} for m in scene.timeline_markers],
    'preset_actions':[a.name for a in bpy.data.actions if a.name.startswith('ENV_PRESET__')],
    'material_color_changes':False,'geometry_repair_report':'spatial_repairs_v3.json'}
record('native_scene_v3.json',native)
for file in HERE.glob('*.py'):
    text=bpy.data.texts.get('V3_'+file.name) or bpy.data.texts.new('V3_'+file.name);text.clear();text.write(file.read_text())
note=bpy.data.texts.get('START_HERE_中文.txt') or bpy.data.texts.new('START_HERE_中文.txt');note.clear()
note.write('天空树 V3：结构与摆布修正版\n使用 File > Open 打开本工程；GLB 使用 Import。\n默认Film_Base第1帧；完整漫游5001–7400，60fps约40秒；室内眼高z=2.225，Rig眼高偏移仍可调整。\n选择ENV_Control切换ENV_PRESET__动作可沿同一路线探索。\n本轮修补具体内容见内嵌 spatial_repairs_v3.json 与 native_scene_v3.json。\n依据剧情线索重建，具体灯光细节待原片核验。\n')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
emit('MASTER_SAVED',objects=native['objects'],seconds=round(time.monotonic()-started,3))

# Import the old export helper only for its copy/export functions. Its V1
# integration/retiming entry point is deliberately never called.
exporter=load('v3_exporter',ROOT/'scripts/finalize_export.py')
exporter.CORE_COLLECTIONS=('TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS','PROPS_V2')
t=time.monotonic();export_scene,objects,stats=exporter.make_export_scene(scene);bpy.context.window.scene=export_scene
for obj in objects:obj.select_set(True)
if objects:bpy.context.view_layer.objects.active=objects[0]
destination=ROOT/'exports/SkyTree_Base.glb';destination.parent.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',use_selection=True,use_visible=True,use_renderable=True,use_active_scene=True,export_apply=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT',export_normals=True,export_texcoords=True,export_yup=True,export_draco_mesh_compression_enable=False,export_gpu_instances=False)
stats.update({'version':'V3','file':'exports/SkyTree_Base.glb','file_size_bytes':destination.stat().st_size,'state':'Film_Base','state_frame':1,'blender_version':bpy.app.version_string,'export_seconds':round(time.monotonic()-t,3),'source_native_fps':60,'geometry_repair_report':'spatial_repairs_v3.json'})
(ROOT/'export_stats_v3.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
emit('GLB_EXPORTED',file_bytes=stats['file_size_bytes'],objects=stats['exported_objects'])
