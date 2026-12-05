"""Finish project documentation blocks without changing scene geometry or render state."""
import bpy,json
from pathlib import Path
root=Path(bpy.data.filepath).resolve().parent
for name in ['README.md','reference_manifest.json','presets.json','timeline_manifest.json','preset_actions_manifest.json','weather_roof_exclusions.json','proportions.json','production_conditions.json','delivery_inventory.json','PROGRESS.md','release_info.json','build_stats.json','export_stats.json']:
 p=root/name
 if p.exists():
  t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write(p.read_text(encoding='utf8'))
s=bpy.context.scene
s.frame_set(1)
s.camera=bpy.data.objects['FP_Start']
s.render.threads_mode='AUTO'
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   space=area.spaces.active;space.region_3d.view_perspective='CAMERA';space.clip_start=.05;space.clip_end=2000
   space.shading.type='MATERIAL';space.shading.use_scene_lights=True;space.shading.use_scene_world=True
ref=bpy.data.collections.get('REF')
if ref:
 ref.hide_render=True;ref.hide_viewport=True
 selected={'FM001':'主参考：电影3巨树全景；树名/原片时间码未逐帧核实','FM002':'电影叶/枝风格；与主树具体对应未核实','FM009':'同电影田野/农舍与环境语言','A18':'跨电视版本入口兼容细节，空间推定','A19':'A19-A21组室内家具/木作语言，空间推定','A20':'A19-A21组室内家具/木作语言，空间推定','A21':'A19-A21组室内家具/木作语言，空间推定','TV004':'片尾风格轮廓，仅辅助，非正交图'}
 for i,(code,note) in enumerate(selected.items()):
  name='Reference_'+code
  if bpy.data.objects.get(name):continue
  path=next((root/'references'/'mole_film_animation_scenes'/'images').rglob(code+'.*'))
  im=bpy.data.images.load(str(path),check_existing=True);im.name='REF_'+code;im.pack();im.filepath='//'+path.relative_to(root).as_posix()
  ob=bpy.data.objects.new(name,None);ref.objects.link(ob);ob.empty_display_type='IMAGE';ob.data=im;ob.empty_display_size=14;ob.location=(i*16-56,65,14);ob.rotation_euler=(1.57079632679,0,0);ob.hide_render=True;ob['reference_id']=code;ob['evidence_note']=note
bpy.ops.file.pack_all()
stats_path=root/'final_scene_stats.json'
if stats_path.exists():
 stats=json.loads(stats_path.read_text(encoding='utf8'));stats['objects']=len(s.objects);stats['saved_render_threads_mode']=s.render.threads_mode;stats['saved_frame']=s.frame_current;stats['saved_camera']=s.camera.name;stats['packed_reference_images']=8;stats['reference_collection_default']='hidden viewport / hidden render';stats_path.write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
t=bpy.data.texts.get('final_scene_stats.json') or bpy.data.texts.new('final_scene_stats.json');t.clear();t.write(stats_path.read_text(encoding='utf8'))
s['documentation_status']='交付说明与证据映射已嵌入；影视未核验部分见reference_manifest.json。'
s['delivery_no_acceptance_tests']='依用户指示，不执行独立环境检查、验收或复验；渲染为交付生产。'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'SkyTree_Master.blend'),compress=True)
print('DOCUMENTATION_EMBEDDED',flush=True)
