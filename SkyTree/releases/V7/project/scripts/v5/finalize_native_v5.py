"""Apply the final authored crown and fixture presentation to the V5 Master.

  blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v5/finalize_native_v5.py
This is a one-time final refinement. Rebuild from V4 and integrate_v5 first.
"""
import bpy,json,resource,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/v5'))
import refine_canopy_fullness,refine_native_presentation

scene=bpy.context.scene
if scene.get('V5_Final_Presentation'):raise RuntimeError('The final V5 presentation is already applied.')
started=time.monotonic();scene.frame_set(1)
fullness=refine_canopy_fullness.apply(bpy,ROOT)
presentation=refine_native_presentation.apply(bpy,ROOT)
for name,data in [('canopy_fullness_v5.json',fullness),('native_presentation_v5.json',presentation)]:
 (ROOT/'reports/v5'/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
native=json.loads((ROOT/'native_scene_v5.json').read_text())
native['intermediate_v5_before_fullness']={k:native[k] for k in ('objects','mesh_objects','mesh_instance_polygons','unique_mesh_polygons')}
meshes=[o for o in scene.objects if o.type=='MESH']
native.update(objects=len(scene.objects),mesh_objects=len(meshes),mesh_instance_polygons=sum(len(o.data.polygons) for o in meshes),
 unique_mesh_polygons=sum(len(me.polygons) for me in {o.data for o in meshes}),
 final_refinement={'fullness_report':'reports/v5/canopy_fullness_v5.json','presentation_report':'reports/v5/native_presentation_v5.json',
 'production_seconds':round(time.monotonic()-started,3),'production_peak_rss_mib':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)})
(ROOT/'native_scene_v5.json').write_text(json.dumps(native,ensure_ascii=False,indent=2)+'\n')
scene['V5_Final_Presentation']=True
scene.frame_set(1);scene.camera=bpy.data.objects['FP_Start']
scene.render.engine='BLENDER_EEVEE_NEXT';scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
# Embed concise durable usage/source documentation before final media is made.
for rel in ['native_scene_v5.json','reports/v5/canopy_fullness_v5.json','reports/v5/native_presentation_v5.json',
            'references/METHOD_RESEARCH_V5.md','references/reference_manifest_v5_addendum.json','release_notes_v5.json']:
 path=ROOT/rel;txt=bpy.data.texts.get(path.name) or bpy.data.texts.new(path.name);txt.clear();txt.write(path.read_text())
guide=bpy.data.texts.get('V5_START_HERE') or bpy.data.texts.new('V5_START_HERE');guide.clear()
guide.write('天空樹 V5\nBlender 4.3.2 / meters / Z-up\nDefault: frame1 Film_Base; FP_Start\nPresets:1,101,201,301,401,501,601,701,801,901\nWalk:5001–7400 @60fps;40s\nDayNight:2501–3101;Seasons:3251–3851;Special:4001–4601;RainAfter:7501–8101\nSelect ENV_Control to edit actual native parameters.\nOpen README.md beside this file for complete Chinese instructions and final media records.\nWeb mobile/standard/high/ultra assets and navigation are in runtime/.\n特殊點燈：依据剧情线索重建，具体灯光细节待原片核验。\nV5 is an authorised original warm-comic adaptation, not a frame-exact film reconstruction.\n')
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V5_FINAL_NATIVE_SAVED',json.dumps({k:native[k] for k in ('objects','mesh_objects','mesh_instance_polygons','leaf_count')}),flush=True)
