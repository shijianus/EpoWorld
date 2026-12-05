"""Render a native 8K view as 16 camera-frustum tiles, without upscaling.

All pixels come from the saved final Blender scene. Horizontal camera fit,
tile focal length and optical shifts preserve the full-frame perspective.
Stitch exact pixel rectangles with stitch_8k_tiles.py after the render.
"""
import bpy,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'previews_v4'/'_tiles_8k';OUT.mkdir(exist_ok=True)
s=bpy.context.scene;s.frame_set(1);s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=1984;s.render.resolution_y=1144;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.use_nodes=False;s.render.film_transparent=False
s.display.render_aa='8';sh=s.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=False;sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_specular_highlight=False;sh.background_type='VIEWPORT';sh.background_color=(.115,.155,.18);s.view_settings.view_transform='Standard';s.view_settings.exposure=0
for name in ['ENV_SKY_WEATHER','SPECIAL_LIGHTS','REF']:bpy.data.collections[name].hide_render=True
camera=bpy.data.objects['V4_Overview'];data=camera.data.copy();camera.data=data;s.camera=camera
base_lens=data.lens;data.sensor_fit='HORIZONTAL';data.lens=base_lens*(7680/1984)
started=time.monotonic();items=[]
for j in range(4):
 for i in range(4):
  # j=0 is the bottom strip. shift_y uses sensor WIDTH units in Blender.
  data.shift_x=(i+.5-2)*(1920/1984);data.shift_y=(j+.5-2)*(1080/1984)
  path=OUT/('tile_%d_%d.png'%(i,j));s.render.filepath=str(path);t=time.monotonic();bpy.ops.render.render(write_still=True)
  items.append({'file':path.name,'column':i,'row_from_bottom':j,'width':1984,'height':1144,'crop_padding_px':32,'shift_x':data.shift_x,'shift_y':data.shift_y,'production_seconds':round(time.monotonic()-t,3)})
  (ROOT/'reports/v4/render_8k_tiles.json').write_text(json.dumps({'version':'V4','source_blend':'SkyTree_Master.blend','camera':'V4_Overview','full_dimensions':[7680,4320],'tile_dimensions':[1984,1144],'output_tile_dimensions':[1920,1080],'overlap_padding_px':32,'base_lens_mm':base_lens,'tile_lens_mm':data.lens,'engine':'BLENDER_WORKBENCH','actual_blender_render':True,'method':'Exact frustum subdivision; no resized or AI-generated pixels','production_seconds':round(time.monotonic()-started,3),'items':items},ensure_ascii=False,indent=2))
  print('V4_8K_TILE',i,j,len(items),flush=True)
