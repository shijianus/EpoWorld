"""Apply the V6 foliage and pastoral interior to checkpoints/10_V5_Before_V6.blend.

blender -b checkpoints/10_V5_Before_V6.blend -t 8 --python-exit-code 1 -P scripts/v6/integrate_v6.py
This creates the actual editable Master, not a script-only placeholder.
"""
import bpy,json,sys,time,resource
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/v6'))
import refine_foliage_v6,refine_interior_v6
import finish_glazing_and_fixture
import install_surface_filter
scene=bpy.context.scene
if scene.get('V6_Integrated'):raise RuntimeError('Rebuild V6 from its retained V5 checkpoint.')
started=time.monotonic();scene.frame_set(1);out=ROOT/'reports/v6';out.mkdir(parents=True,exist_ok=True)
before={'objects':len(scene.objects),'mesh_objects':sum(o.type=='MESH' for o in scene.objects),'mesh_instance_polygons':sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH')}
print('V6_BUILD_FOLIAGE',flush=True)
foliage=refine_foliage_v6.apply(bpy,ROOT)
(out/'foliage_v6.json').write_text(json.dumps(foliage,ensure_ascii=False,indent=2)+'\n')
print('V6_BUILD_INTERIOR',flush=True)
interior=refine_interior_v6.apply(bpy,ROOT)
interior['glazing_and_practical']=finish_glazing_and_fixture.apply()
interior['new_objects']=sorted(set(interior['new_objects']+interior['glazing_and_practical'].get('added_living_window_curtain_objects',[])))
interior['added_objects_count']=len(interior['new_objects'])
interior['tier_objects']={str(t):sum(bpy.data.objects[n].get('v6_detail_tier')==t for n in interior['new_objects']) for t in range(4)}
surface_filter=install_surface_filter.apply()
(out/'interior_v6.json').write_text(json.dumps(interior,ensure_ascii=False,indent=2)+'\n')
env=bpy.data.objects['ENV_Control']
for name in ('Interior_Ceiling_Light','Interior_Window_Fill','V6_Window_Soft_Daylight'):
    ob=bpy.data.objects.get(name)
    if ob:ob['v6_runtime_light']=True

# New bark retains real rain-wetness and upward frost response. Woodwork inside
# remains dry, rather than driving every material with global rain.
bark=bpy.data.materials['V6_Bark_Grain'];nt=bark.node_tree;n=nt.nodes;l=nt.links
bs=next(x for x in n if x.type=='BSDF_PRINCIPLED')
old_color=bs.inputs['Base Color'].links[0].from_socket
geom=n.new('ShaderNodeNewGeometry');geom.location=(-500,-500)
sep=n.new('ShaderNodeSeparateXYZ');sep.location=(-300,-500);l.new(geom.outputs['Normal'],sep.inputs[0])
mask=n.new('ShaderNodeMath');mask.operation='SUBTRACT';mask.inputs[1].default_value=.35;l.new(sep.outputs['Z'],mask.inputs[0])
fac=n.new('ShaderNodeMath');fac.operation='MULTIPLY';fac.use_clamp=True;l.new(mask.outputs[0],fac.inputs[0])
d=fac.inputs[1].driver_add('default_value').driver;v=d.variables.new();v.name='s';v.type='SINGLE_PROP';v.targets[0].id=env;v.targets[0].data_path='["snow_cover"]';d.expression='s*1.54'
mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[2].default_value=(.75,.81,.81,1);l.new(fac.outputs[0],mix.inputs[0]);l.new(old_color,mix.inputs[1]);l.new(mix.outputs[0],bs.inputs['Base Color'])
old_rough=bs.inputs['Roughness'].links[0].from_socket
wet=n.new('ShaderNodeMath');wet.operation='MULTIPLY';l.new(old_rough,wet.inputs[0]);l.new(wet.outputs[0],bs.inputs['Roughness'])
d=wet.inputs[1].driver_add('default_value').driver;v=d.variables.new();v.name='w';v.type='SINGLE_PROP';v.targets[0].id=env;v.targets[0].data_path='["wetness"]';d.expression='1-.36*min(1,max(0,w))'
for ob in scene.objects:
    if ob.type in ('MESH','CURVE') and ob.name.startswith(('V6_CrownBranches_','V6_CrownSupport_')):
        refine_interior_v6.assign(ob,bark)

for ob in list(bpy.data.collections['CAMERAS'].all_objects):
    if ob.type=='CAMERA' and ob.name.startswith('V5_'):
        name=ob.name.replace('V5_','V6_',1)
        new=ob.copy();new.data=ob.data.copy();new.name=name;bpy.data.collections['CAMERAS'].objects.link(new)
overview=bpy.data.objects['V6_Overview'];overview.location=(50,-95,39)
overview.rotation_euler=(Vector((0,0,16.3))-overview.location).to_track_quat('-Z','Y').to_euler();overview.data.lens=43
for name,pos,target,lens in [('V6_Interior_Materials',(1.1,-.9,1.95),(-.7,1.0,1.7),27),('V6_Lower_Canopy',(7,-22,11.5),(0,0,19),30)]:
    ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));bpy.data.collections['CAMERAS'].objects.link(ob)
    ob.location=pos;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.lens=lens;ob.data.clip_end=650
scene['V6_Integrated']=True
scene['SkyTree_Release']='V6 · 森蔭與木香 / Dense Canopy and Pastoral Craft'
scene['V6_Art_Origin']='Authorised original warm-comic design; method references are not Mole film evidence.'
env['v6_quality']='Mobile/Standard/High/Ultra: continuous crown on every tier; material textures and small craft details scale by profile.'
env['v6_art_direction']='濃密闊葉內外層與下垂葉裙；田園木作、亞麻、藤編和陶器。原創改編。'
scene.frame_set(1);scene.camera=bpy.data.objects['FP_Start'];scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100;scene.render.fps=60
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.type='SOLID';area.spaces.active.shading.color_type='MATERIAL'
meshes=[o for o in scene.objects if o.type=='MESH']
native={'version':'V6','blender_version':bpy.app.version_string,'render_engine':scene.render.engine,'default_output':[1920,1080],
 'optional_8k_output':[7680,4320],'fps':60,'default_camera':scene.camera.name,'default_frame':1,'default_viewport':'SOLID material colors',
 'before':before,'objects':len(scene.objects),'mesh_objects':len(meshes),'mesh_instance_polygons':sum(len(o.data.polygons) for o in meshes),
 'unique_mesh_polygons':sum(len(m.polygons) for m in {o.data for o in meshes}),'leaf_count':foliage['new_leaf_count'],
 'foliage_patch_count':foliage['patch_count'],'presets':dict(zip(['Film_Base','Spring_Morning','Summer_Day','Autumn_Sunset','Winter_Snow','Clear_Night','Cloudy_Day','Mist_Morning','Rain_After','Film_LightsOn'],[1,101,201,301,401,501,601,701,801,901])),
 'walk_frames':[5001,7400],'walk_seconds':40,'environment_parameters':{k:env[k] for k in env.keys() if isinstance(env[k],(int,float,str))},
 'production_seconds':round(time.monotonic()-started,3),'production_peak_rss_mib':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),
 'compositor_finish':{'method':'ANISOTROPIC_KUWAHARA','size_pixels':3,'mix':float(env['illustration_finish']),'before_glare':True,'ai_generated':False},
 'new_geometry_reports':['reports/v6/foliage_v6.json','reports/v6/interior_v6.json'],
 'native_surface_filter':surface_filter,
 'performance_scope':'Actual production counts only; not a measured phone or PC frame-rate claim.'}
(ROOT/'native_scene_v6.json').write_text(json.dumps(native,ensure_ascii=False,indent=2)+'\n')
for rel in ['native_scene_v6.json','reports/v6/foliage_v6.json','reports/v6/interior_v6.json','references/METHOD_RESEARCH_V6.md']:
    p=ROOT/rel
    if p.exists():
        txt=bpy.data.texts.get(p.name) or bpy.data.texts.new(p.name);txt.clear();txt.write(p.read_text())
guide=bpy.data.texts.get('V6_START_HERE') or bpy.data.texts.new('V6_START_HERE');guide.clear()
guide.write('天空樹 V6 · 森蔭與木香\nBlender 4.3.2 / 米 / Z-up\n預設：frame1, FP_Start\n預設幀：1/101/201/301/401/501/601/701/801/901\n漫遊5001–7400 @60fps；晝夜2501–3101；四季3251–3851；點燈4001–4601；雨後7501–8101\nENV_Control保留原生可編輯狀態；illustration_finish=.35。\n分級GLB與完整本地網站見runtime和site_source；手機單檔HTML見根目錄。\n本版是獲授權的原創田園改編，不聲稱電影逐格還原。\n特殊點燈：依据剧情线索重建，具体灯光细节待原片核验。\n')
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V6_NATIVE_SAVED',json.dumps({k:native[k] for k in ('objects','mesh_objects','mesh_instance_polygons','leaf_count','production_seconds')}),flush=True)
