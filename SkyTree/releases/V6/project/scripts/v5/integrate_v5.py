"""Build and save the editable V5 scene from the retained V4 checkpoint.

  blender -b checkpoints/09_V4_Before_V5.blend -t 6 --python-exit-code 1 -P scripts/v5/integrate_v5.py
"""
import bpy,json,sys,time,resource
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts/v5'))
import refine_art_and_structure
started=time.monotonic();scene=bpy.context.scene
if scene.get('V5_Integrated'):raise RuntimeError('V5 is already integrated. Rebuild from the retained V4 checkpoint.')
scene.frame_set(1);out=ROOT/'reports/v5';out.mkdir(parents=True,exist_ok=True)
before={'objects':len(scene.objects),'mesh_objects':sum(o.type=='MESH' for o in scene.objects),
        'mesh_instance_polygons':sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH')}
print('V5_APPLY_ART',flush=True)
art=refine_art_and_structure.apply(bpy,ROOT)
(out/'art_structure_v5.json').write_text(json.dumps(art,ensure_ascii=False,indent=2)+'\n')
print('V5_ART_FINISHED',json.dumps(art['after'],ensure_ascii=False),flush=True)
import consolidate_native_batches
batches=consolidate_native_batches.apply(bpy,ROOT)
(out/'native_batches_v5.json').write_text(json.dumps(batches,ensure_ascii=False,indent=2)+'\n')
print('V5_BATCHES_FINISHED',flush=True)

def camera(name,position,target,lens):
 ob=bpy.data.objects.get(name)
 if ob is None:
  ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));bpy.data.collections['CAMERAS'].objects.link(ob)
 ob.location=position;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.lens=lens;ob.data.clip_end=1000
 return ob
camera('V5_Overview',(46,-88,37),(0,0,16.0),43)
camera('V5_Entrance_Warm',(4.8,-11.0,2.6),(0,-4.7,2.7),32)
camera('V5_Canopy_Rhythm',(17,-32,18),(0,0,23),38)
camera('V5_House',(11,-15,9.5),(4,-2,7.6),40)
camera('V5_Interior',(0,-2.95,2.225),(-.4,.8,2.20),21)
camera('V5_Approach',(0,-49,.248),(0,0,17),28.25)
env=bpy.data.objects['ENV_Control']
env['v5_art_direction']='原創溫暖漫畫風；Film_Base 保留為相容預設名稱，V5造型與配色不再聲稱電影逐畫面還原。'
env['v5_runtime_quality']='Mobile / Standard / High / Ultra assets are independent exports; native controls remain editable.'

# Safe native default: material-color solid navigation. Full native rendering
# remains available on demand, instead of forcing an 8K rendered viewport.
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sh=area.spaces.active.shading;sh.type='SOLID';sh.color_type='MATERIAL';sh.light='STUDIO';sh.show_shadows=True
   area.spaces.active.clip_end=650
scene.frame_set(1);scene.camera=bpy.data.objects['FP_Start'];scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100;scene.render.fps=60;scene.render.fps_base=1.
if hasattr(scene,'eevee'):
 scene.eevee.taa_render_samples=64
 if hasattr(scene.eevee,'use_raytracing'):scene.eevee.use_raytracing=False
 if hasattr(scene.eevee,'volumetric_samples'):scene.eevee.volumetric_samples=16
 if hasattr(scene.eevee,'volumetric_tile_size'):scene.eevee.volumetric_tile_size='16'
scene['V5_Integrated']=True;scene['SkyTree_Release']='V5 · Warm Canopy / Device Budgets / Playable Exploration'
scene['V5_8K_Note']='7680×4320 is an optional still-render preset; default production size is 1920×1080. No realtime 8K60 claim.'
scene['V5_Art_Origin']='Original project design authorised by user; historical Mole references retained with their original evidence labels.'
mesh_objects=[o for o in scene.objects if o.type=='MESH']
native={'version':'V5','blender_version':bpy.app.version_string,'render_engine':scene.render.engine,'default_output':[1920,1080],
 'optional_8k_output':[7680,4320],'fps':60,'default_camera':scene.camera.name,'default_frame':1,'default_viewport':'SOLID material colors',
 'before':before,'objects':len(scene.objects),'mesh_objects':len(mesh_objects),
 'mesh_instance_polygons':sum(len(o.data.polygons) for o in mesh_objects),'unique_mesh_polygons':sum(len(m.polygons) for m in {o.data for o in mesh_objects}),
 'leaf_count':scene.get('V5_Canopy_Leaf_Count'),
 'presets':dict(zip(['Film_Base','Spring_Morning','Summer_Day','Autumn_Sunset','Winter_Snow','Clear_Night','Cloudy_Day','Mist_Morning','Rain_After','Film_LightsOn'],[1,101,201,301,401,501,601,701,801,901])),
 'walk_frames':[5001,7400],'walk_seconds':40,'environment_parameters':{k:env[k] for k in env.keys() if isinstance(env[k],(int,float,str))},
 'production_seconds':round(time.monotonic()-started,3),'production_peak_rss_mib':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),
 'performance_scope':'Actual authored scene counts and production resource use; target-device frame times are not inferred.'}
(ROOT/'native_scene_v5.json').write_text(json.dumps(native,ensure_ascii=False,indent=2)+'\n')
for path in [ROOT/'native_scene_v5.json',out/'art_structure_v5.json',out/'native_batches_v5.json',ROOT/'references/METHOD_RESEARCH_V5.md']:
 if path.exists():
  txt=bpy.data.texts.get(path.name) or bpy.data.texts.new(path.name);txt.clear();txt.write(path.read_text())
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V5_MASTER_SAVED',json.dumps({k:native[k] for k in ('objects','mesh_objects','mesh_instance_polygons','leaf_count','production_seconds')}),flush=True)
