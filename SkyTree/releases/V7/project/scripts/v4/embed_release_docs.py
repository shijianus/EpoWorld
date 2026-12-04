"""Embed the finished release documents into the native Master; geometry stays.

blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v4/embed_release_docs.py
Hash inventories are intentionally NOT embedded (they include the Master).
"""
import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
paths=[ROOT/'README.md',ROOT/'CHANGELOG.md',ROOT/'release_notes_v4.json',ROOT/'reference_manifest.json',ROOT/'references/METHOD_RESEARCH_V4.md',ROOT/'references/method_research_v4.json',ROOT/'spatial_repairs_v4.json',ROOT/'native_scene_v4.json',ROOT/'export_stats_v4.json',ROOT/'render_production_v4.json',ROOT/'production_conditions.json']+list((ROOT/'scripts/v4').glob('*.py'))
for path in paths:
 if path.is_file():
  name=path.name if path.suffix!='.py' else 'V4_'+path.name
  t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write(path.read_text())
start=bpy.data.texts.get('START_HERE_中文.txt') or bpy.data.texts.new('START_HERE_中文.txt')
start.clear();start.write('天空樹 V4｜真實枝葉層級・木構樹屋・連續室內裝潢\n\n完整操作與限制請看 README.md。\nENV_Control：預設帧1,101,201,301,401,501,601,701,801,901。\nFP_Start：5001—7400，原生60fps、40秒。\n四個上部樹屋是封閉背面的觀景小室，沒有宣稱連續上層通路。\nGLB/HTML是基礎材質模型；完整天空、季節、天氣與動畫以本.blend為準。\n實際媒體清單：render_production_v4.json。8K輸出設定與60fps時間線不代表任意電腦可即時8K60。\nFilm_LightsOn：依据剧情线索重建，具体灯光细节待原片核验。\n')
s=bpy.context.scene;s.frame_set(1);s.camera=bpy.data.objects['FP_Start'];s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=7680;s.render.resolution_y=4320;s.render.resolution_percentage=100;s.render.fps=60;s.render.fps_base=1
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V4_FINISHED_DOCUMENTS_EMBEDDED',len(paths),flush=True)
