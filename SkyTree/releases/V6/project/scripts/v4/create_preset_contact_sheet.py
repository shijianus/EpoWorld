"""Lay out the ten actual final-native-scene preset renders for comparison.

This is a labelled downscaled contact sheet, never a new 3D render or an
upscaled image. The ten original 960x540 images remain in the package.
Run with host Python and Pillow after render_release.py --job presets.
"""
import json,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'previews_v4'
names=['Film_Base','Spring_Morning','Summer_Day','Autumn_Sunset','Winter_Snow',
       'Clear_Night','Cloudy_Day','Mist_Morning','Rain_After','Film_LightsOn']
started=time.monotonic()
try:
    title_font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',27)
    label_font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19)
    small_font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
except OSError:
    title_font=label_font=small_font=ImageFont.load_default()
width,height=2464,752
canvas=Image.new('RGB',(width,height),(239,242,231))
draw=ImageDraw.Draw(canvas)
draw.rectangle((0,0,width,80),fill=(21,60,46))
draw.text((30,20),'SKYTREE / V4   —   TEN PRESETS, ONE CAMERA',font=title_font,fill=(239,244,225))
draw.text((30,58),'Actual Blender Cycles renders · downscaled comparison sheet · originals: 960 × 540',font=small_font,fill=(191,209,176))
sources=[]
for index,name in enumerate(names):
    source=OUT/('preset_'+name+'.png')
    original=Image.open(source).convert('RGB')
    panel=original.resize((480,270),Image.Resampling.LANCZOS)
    x=12+(index%5)*490;y=94+(index//5)*322
    draw.rectangle((x,y,x+480,y+309),fill=(255,255,249))
    canvas.paste(panel,(x,y))
    draw.text((x+12,y+278),name,font=label_font,fill=(32,66,48))
    sources.append(str(source.relative_to(ROOT)))
draw.text((24,730),'Workbench structure views and the full native 8K image are separate files. Native environment controls remain editable in SkyTree_Master.blend.',font=small_font,fill=(83,105,80))
path=OUT/'SkyTree_V4_Ten_Presets_Contact_Sheet.png'
canvas.save(path,compress_level=5)
item={'file':str(path.relative_to(ROOT)),'path':str(path.relative_to(ROOT)),
      'release_version':'V4','status':'reported_complete','label':'10個實際預設渲染的同機位對比總覽',
      'kind':'comparison_sheet','camera':'V4_Overview','width':width,'height':height,
      'engine':'CYCLES','media_type':'image','actual_blender_render':True,
      'source_blend':'SkyTree_Master.blend','composited_contact_sheet':True,
      'source_images':sources,'source_render_samples':12,'source_dimensions':[960,540],
      'display_panel_dimensions':[480,270],'upscaled':False,
      'production_seconds':round(time.monotonic()-started,3),'file_bytes':path.stat().st_size,
      'notes':'Layout made from the ten actual rendered source images. Each panel is downscaled, labelled and otherwise unchanged; this is not a separate native camera render.'}
(ROOT/'reports/v4/media_contactsheet.json').write_text(json.dumps({'version':'V4','source_blend':'SkyTree_Master.blend','blender_version':'4.3.2','items':[item],'notes':['A labelled contact sheet accompanies the ten unchanged original preset renders.']},ensure_ascii=False,indent=2)+'\n')
print(json.dumps(item,ensure_ascii=False),flush=True)
