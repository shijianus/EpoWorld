"""Embed current V3 delivery documentation without modifying geometry or color.

Run after prepare_v3_delivery.py --no-zip and before final ZIP assembly:
blender -b SkyTree_Master.blend -P scripts/v3/finalize_delivery_docs.py
"""
import bpy
import json
from pathlib import Path

root = Path(bpy.data.filepath).resolve().parent
usage = '选择ENV_Control，在Action Editor下拉框选择ENV_PRESET__状态名，播放5001–7400；返回ENV_Timeline_All_States并跳到帧1恢复默认。'
note = '40秒路线按各段水平距离分配移动时长；树冠与室内各停留0.8秒。沿已清出的环路到入口，经四级台阶进入中央净通道并返回。视向采用最短角yaw与pitch插值，Euler Y固定0。Walk/Fly不是游戏角色碰撞控制器。'
bpy.data.objects['ENV_Control']['native_preset_usage'] = usage

for filename in ('native_scene_v3.json', 'spatial_repairs_v3.json'):
    path = root / filename
    data = json.loads(path.read_text())
    route = data.get('camera_route') or data.get('timeline', {}).get('first_person_walk')
    if route:
        route['note'] = note
        route['source_script'] = 'scripts/v3/integrate_spatial_repair.py'
    if 'parameters' in data:
        data['parameters']['native_preset_usage'] = usage
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

files = ['README.md', 'native_scene_v3.json', 'spatial_repairs_v3.json',
         'export_stats_v3.json', 'presets.json', 'timeline_manifest.json',
         'preset_actions_manifest.json', 'geometry_preview_production_v3.json',
         'reference_manifest.json', 'scripts/environment_controls.json']
files += [str(p.relative_to(root)) for p in (root/'scripts/v3').glob('*.py')]
for filename in files:
    path = root / filename
    if not path.is_file():
        continue
    name = 'V3_' + path.name if path.suffix == '.py' else path.name
    text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    text.clear()
    text.write(path.read_text())

scene = bpy.context.scene
scene.frame_set(1)
scene.camera = bpy.data.objects['FP_Start']
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'SkyTree_Master.blend'), compress=True)
print('V3 current documentation embedded; geometry, materials and animation preserved.', flush=True)
