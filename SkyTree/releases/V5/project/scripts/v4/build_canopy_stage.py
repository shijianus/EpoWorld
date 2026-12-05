import bpy,sys,json
from pathlib import Path
ROOT=Path(bpy.data.filepath).resolve().parent
sys.path.insert(0,str(ROOT/'scripts/v4'))
import refine_canopy
r=refine_canopy.apply(bpy)
(ROOT/'reports/v4/canopy_refinement_v4.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
bpy.context.scene['SkyTree_Release']='V4 work in progress; canopy stage'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'checkpoints/06_V4_Canopy_Stage.blend'),compress=True)
s=bpy.context.scene;s.frame_set(1);s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.use_nodes=False
s.display.render_aa='8';sh=s.display.shading;sh.light='STUDIO';sh.color_type='SINGLE';sh.single_color=(.54,.61,.57);sh.show_shadows=False;sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_specular_highlight=False;sh.background_type='VIEWPORT';sh.background_color=(.12,.15,.17)
s.view_settings.view_transform='Standard';s.view_settings.exposure=0
for n in ['ENV_SKY_WEATHER','SPECIAL_LIGHTS','REF']:bpy.data.collections[n].hide_render=True
for name in ['V3_Structure_Front','V3_Crown_Underside']:
 s.camera=bpy.data.objects[name];s.render.filepath=str(ROOT/('reports/v4/canopy_stage_'+name+'.png'));bpy.ops.render.render(write_still=True)
print('V4_CANOPY_STAGE_FINISHED',r['after']['leaves'],flush=True)
