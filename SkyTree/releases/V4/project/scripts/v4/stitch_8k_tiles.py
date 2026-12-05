"""Paste the 16 actual rendered tile rectangles into their native 8K canvas."""
import json,shutil,time
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];data=json.loads((ROOT/'reports/v4/render_8k_tiles.json').read_text());items=data['items']
if len(items)!=16:raise RuntimeError('The 8K production tiles are not all complete.')
canvas=Image.new('RGB',(7680,4320));folder=ROOT/'previews_v4/_tiles_8k'
for item in items:
 image=Image.open(folder/item['file']).crop((32,32,1952,1112));canvas.paste(image,(item['column']*1920,(3-item['row_from_bottom'])*1080))
path=ROOT/'previews_v4/SkyTree_V4_8K_Structure.png';canvas.save(path,compress_level=5)
item={'file':str(path.relative_to(ROOT)),'path':str(path.relative_to(ROOT)),'release_version':'V4','status':'reported_complete','label':'原生8K材質與結構展示；16個實際渲染視錐拼接','kind':'8k_structure','camera':'V4_Overview','frame':1,'width':7680,'height':4320,'engine':'BLENDER_WORKBENCH','media_type':'image','actual_blender_render':True,'source_blend':'SkyTree_Master.blend','file_bytes':path.stat().st_size,'production_seconds':data['production_seconds'],'native_resolution':True,'upscaled':False,'tile_count':16,'notes':'Studio material-color rendering. Full scene environment stays in native Blender. Pixel rectangles are pasted without interpolation.'}
thumb_started=time.monotonic();thumbnail=ROOT/'previews_v4/SkyTree_V4_8K_Structure_Thumbnail.png'
canvas.resize((1920,1080),Image.Resampling.LANCZOS).save(thumbnail,compress_level=5)
thumb_item={'file':str(thumbnail.relative_to(ROOT)),'path':str(thumbnail.relative_to(ROOT)),'release_version':'V4','status':'reported_complete','label':'Workbench結構預覽縮圖，縮小自實際8K渲染','kind':'preview_thumbnail','camera':'V4_Overview','frame':1,'width':1920,'height':1080,'engine':'BLENDER_WORKBENCH','media_type':'image','actual_blender_render':True,'source_blend':'SkyTree_Master.blend','source_image':str(path.relative_to(ROOT)),'file_bytes':thumbnail.stat().st_size,'production_seconds':round(time.monotonic()-thumb_started,3),'native_resolution':False,'upscaled':False,'downscaled_thumbnail':True,'notes':'Display-only 1920x1080 thumbnail downsampled from the actual native 7680x4320 structure image. It is not presented as an 8K file or a full environment render.'}
(ROOT/'reports/v4/media_hero8k.json').write_text(json.dumps({'version':'V4','source_blend':'SkyTree_Master.blend','blender_version':'4.3.2','items':[item,thumb_item],'notes':['8K image is built from native-resolution rendered frustum tiles, without upscaling.','A separate clearly labelled downscaled thumbnail is provided for the website.']},ensure_ascii=False,indent=2))
shutil.rmtree(folder)
print(json.dumps(item,ensure_ascii=False),flush=True)
