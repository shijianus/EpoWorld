"""Build V7 from the actual V5 checkpoint, never from V6 leaf geometry.

blender -b checkpoints/00_V5_Original.blend -t 8 --python-exit-code 1 -P scripts/v7/integrate_v7.py -- --stage all
--stage canopy writes a production checkpoint; --stage final reads it and
adds the reference-based interior without rebuilding the canopy.
"""
import bpy,json,sys,time,resource,argparse,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/v7'))
args=argparse.ArgumentParser();args.add_argument('--stage',choices=['all','canopy','final'],default='all')
opt=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
scene=bpy.context.scene;scene.frame_set(1);started=time.monotonic()
out=ROOT/'reports/v7';out.mkdir(parents=True,exist_ok=True)
def record(name,data):(out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if opt.stage in ('all','canopy'):
    import refine_canopy_v7
    print('V7_APPLY_V5_CANOPY_AND_GOLD',flush=True)
    canopy=refine_canopy_v7.apply(bpy,ROOT)
    original=ROOT/'checkpoints/00_V5_Original.blend'
    canopy['source_checkpoint']='checkpoints/00_V5_Original.blend'
    canopy['source_checkpoint_sha256']=hashlib.sha256(original.read_bytes()).hexdigest()
    record('canopy_v7.json',canopy)
else:canopy=json.loads((out/'canopy_v7.json').read_text())
if opt.stage=='canopy':
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'checkpoints/01_V7_Canopy.blend'),compress=True)
    print('V7_CANOPY_CHECKPOINT',canopy['total_main_tree_leaf_count'],flush=True)
    raise SystemExit(0)
import rebuild_interior_v7,author_walk_v7,install_surface_filter
print('V7_APPLY_REFERENCE_INTERIOR',flush=True)
interior=rebuild_interior_v7.apply(bpy,ROOT)
# Existing window panes keep their geometry, but use transmissive glass.
# This adds no curtain, fixture, ornament or new opening to the reference room.
glass=bpy.data.materials.get('Window_Blue')
if glass:
    glass.use_nodes=True;glass.diffuse_color=(.66,.81,.76,.30);glass['v7_material_family']='glass'
    nodes=glass.node_tree.nodes;nodes.clear();bs=nodes.new('ShaderNodeBsdfPrincipled');output=nodes.new('ShaderNodeOutputMaterial')
    bs.inputs['Base Color'].default_value=(.82,.93,.89,1);bs.inputs['Roughness'].default_value=.13
    bs.inputs['IOR'].default_value=1.45;bs.inputs['Transmission Weight'].default_value=.98
    glass.node_tree.links.new(bs.outputs['BSDF'],output.inputs['Surface'])
    interior['existing_glazing']={'material':'Window_Blue','transmission':.98,'roughness':.13,'ior':1.45,
      'scope':'Existing panes only; no added decorations. Runtime transparent approximation is not native refraction.'}
record('interior_v7.json',interior)
route=author_walk_v7.apply(bpy,ROOT)
surface_filter=install_surface_filter.apply()
env=bpy.data.objects['ENV_Control'];env['illustration_finish']=.35
def camera(name,position,target,lens=40):
    ob=bpy.data.objects.get(name)
    if ob is None:
        ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));bpy.data.collections['CAMERAS'].objects.link(ob)
    ob.location=position;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.lens=lens;ob.data.clip_start=.05;ob.data.clip_end=650
    return ob
for ob in list(bpy.data.collections['CAMERAS'].all_objects):
    if ob.type=='CAMERA' and ob.name.startswith('V5_'):
        clone=ob.copy();clone.data=ob.data.copy();clone.name=ob.name.replace('V5_','V7_',1);bpy.data.collections['CAMERAS'].objects.link(clone)
camera('V7_Overview',(50,-95,39),(0,0,16.3),43)
camera('V7_Interior',(1.45,-2.3,2.225),(-.65,.9,1.55),22)
camera('V7_Interior_Reference_View',(.2,-2.9,2.225),(-.30,1.3,1.85),22)
camera('V7_Lower_Canopy',(7,-22,7.8),(0,0,13.7),30)
camera('V7_Golden_Canopy',(27,-53,18),(0,0,15.5),40)
scene['V7_Integrated']=True;scene['SkyTree_Release']='V7 · V5葉型回復・繁冠金葉・原片室內'
scene['V7_Reference_Interior']='TV007–TV009, same CCTV episode; visible props rebuilt inside retained V5 cavity. Unseen layout/scale are engineering reconstruction.'
scene['V7_Art_Origin']='User-directed V5 appearance restoration, lower foliage extension and whole-crown gold; no V6 pastoral decoration.'
env['v7_special_notice']='依使用者指定的全冠金色發光重建，具體原片幀與點亮節奏待核驗。'
scene.frame_set(1);scene.camera=bpy.data.objects['FP_Start'];scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100;scene.render.fps=60
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.shading.type='SOLID';area.spaces.active.shading.color_type='MATERIAL'
meshes=[o for o in scene.objects if o.type=='MESH']
native={'version':'V7','blender_version':bpy.app.version_string,'render_engine':scene.render.engine,
  'default_output':[1920,1080],'optional_8k_output':[7680,4320],'fps':60,'default_camera':scene.camera.name,'default_frame':1,
  'objects':len(scene.objects),'mesh_objects':len(meshes),'mesh_instance_polygons':sum(len(o.data.polygons) for o in meshes),
  'unique_mesh_polygons':sum(len(m.polygons) for m in {o.data for o in meshes}),
  'leaf_count':canopy['total_main_tree_leaf_count'],'preserved_v5_leaves':canopy['preserved_original_leaf_count'],
  'presets':dict(zip(['Film_Base','Spring_Morning','Summer_Day','Autumn_Sunset','Winter_Snow','Clear_Night','Cloudy_Day','Mist_Morning','Rain_After','Film_LightsOn'],[1,101,201,301,401,501,601,701,801,901])),
  'walk_frames':[5001,7400],'walk_seconds':40,
  'environment_parameters':{k:env[k] for k in env.keys() if isinstance(env[k],(int,float,str))},
  'production_seconds':round(time.monotonic()-started,3),'production_peak_rss_mib':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),
  'compositor_finish':{'method':'ANISOTROPIC_KUWAHARA','size_pixels':3,'mix':float(env['illustration_finish']),'before_glare':True,'ai_generated':False},
  'native_surface_filter':surface_filter,
  'new_geometry_reports':['reports/v7/canopy_v7.json','reports/v7/interior_v7.json','reports/v7/camera_route_v7.json'],
  'special_state':canopy['golden_state'],'performance_scope':'Actual generation counts and production resource records; no phone/PC performance benchmark or 8K60 assertion.'}
(ROOT/'native_scene_v7.json').write_text(json.dumps(native,ensure_ascii=False,indent=2)+'\n')
for rel in ['native_scene_v7.json','reports/v7/canopy_v7.json','reports/v7/interior_v7.json','references/REFERENCE_RESEARCH_V7.md']:
    p=ROOT/rel
    if p.exists():
        txt=bpy.data.texts.get(p.name) or bpy.data.texts.new(p.name);txt.clear();txt.write(p.read_text())
guide=bpy.data.texts.get('V7_START_HERE') or bpy.data.texts.new('V7_START_HERE');guide.clear()
guide.write('天空樹 V7\nBlender4.3.2 / 米 / Z-up\nV5實際葉型與常態材質回復，新增分叉以下連續葉層。\nTV007–TV009同集室內家具；樹腔/開口保留V5，尺寸與背面屬工程推定。\nENV_Control.special_light_mix控制全部主樹葉片金色轉換；special_light_strength控制發光與同步燈光。\n依使用者指定的全冠金色發光重建，具體原片幀與點亮節奏待核驗。\n預設1/101/201/301/401/501/601/701/801/901；漫遊5001–7400@60fps約40秒。\n完整功能以本.blend為準；GLB為基準匯出，Web另有全冠金色近似。\n')
for txt in list(bpy.data.texts):
    if txt!=guide and ('START_HERE' in txt.name or txt.name.startswith('native_scene_v')):
        if txt.name!='native_scene_v7.json' and not txt.name.startswith('ARCHIVED_'):txt.name='ARCHIVED_'+txt.name
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V7_NATIVE_SAVED',json.dumps({k:native[k] for k in ('objects','mesh_objects','leaf_count','production_seconds')}),flush=True)
