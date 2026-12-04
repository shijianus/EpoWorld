"""Produce actual V3 neutral geometry views from the saved repaired Master.
No model changes or Master save. These previews explain structure, not color grading.
"""
import bpy,json,time
from pathlib import Path
ROOT=Path(bpy.data.filepath).resolve().parent;OUT=ROOT/'previews_v3';OUT.mkdir(exist_ok=True)
s=bpy.context.scene;s.frame_set(1)
s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False;s.use_nodes=False
s.display.render_aa='8';sh=s.display.shading;sh.light='STUDIO';sh.color_type='SINGLE';sh.single_color=(.59,.62,.61)
sh.show_shadows=False;sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_specular_highlight=False;sh.background_type='VIEWPORT';sh.background_color=(.12,.15,.17)
s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.view_settings.gamma=1
for name in ['ENV_SKY_WEATHER','SPECIAL_LIGHTS','REF']:
 c=bpy.data.collections.get(name)
 if c:c.hide_render=True
report={'version':'V3','blender_version':bpy.app.version_string,'source_blend':'SkyTree_Master.blend','engine':'BLENDER_WORKBENCH','style':'neutral geometry preview','width':1280,'height':720,'items':[],'notes':['Actual renders of the saved V3 geometry. Neutral surface override and studio lighting are temporary preview settings.','No AI concept image, upscaling, external scene or old release render is used.','The native Master retains its existing material colors, environment systems and full detail.']}
views=[('01_Structure_Front','V3_Structure_Front','完整树形与结构连接'),('02_Structure_Rear','V3_Structure_Rear','后方树屋与连续木体'),('03_Bay_Connections','V3_Bay_Connections','树屋退距、承托与背部接点'),('04_Entry_Connection','V3_Entry_Connection','真实门洞、外开门与连续台阶'),('05_Interior_Clear_Path','V3_Interior_Clear_Path','家具落地与中央净通道'),('06_Courtyard_Circulation','V3_Courtyard_Circulation','环路缺口与庭院摆布'),('07_Crown_Underside','V3_Crown_Underside','有支撑的叶枝与树冠内部')]
views=views[3:5]+views[:3]+views[5:]
for filename,name,label in views:
 s.camera=bpy.data.objects[name];s.render.filepath=str(OUT/(filename+'.png'));start=time.monotonic();bpy.ops.render.render(write_still=True)
 item={'file':'previews_v3/'+filename+'.png','camera':name,'label':label,'width':1280,'height':720,'seconds':round(time.monotonic()-start,3),'actual_blender_render':True,'neutral_geometry_preview':True,'file_bytes':(OUT/(filename+'.png')).stat().st_size}
 report['items'].append(item);(ROOT/'geometry_preview_production_v3.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(item,ensure_ascii=False),flush=True)
