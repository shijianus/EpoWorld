"""Assemble delivery notes from completed rendering production reports.

Run with ordinary Python after render_frames.py has encoded every requested clip:
  python3 scripts/finalize_delivery_metadata.py

This authors documentation and a production inventory. It does not open a
model, inspect an image, decode a video, or perform an acceptance test.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
PREVIEWS = ROOT / 'previews'
presets = json.loads((PREVIEWS / 'render_production_presets.json').read_text(encoding='utf-8'))
weather_report = PREVIEWS / 'render_production_weather.json'
weather = json.loads(weather_report.read_text(encoding='utf-8')) if weather_report.exists() else {'items': []}
weather_items = {item['file']: item for item in weather['items']}
presets['items'] = [dict(weather_items.get(item['file'], item), production_report=('render_production_weather.json' if item['file'] in weather_items else 'render_production_presets.json')) for item in presets['items']]
presets['job'] = 'presets_final_inventory'
presets['summed_image_production_seconds'] = round(sum(item['seconds'] for item in presets['items']), 3)
presets['note'] = '当前十张交付预设图的实际生产记录；冬季与雨后两图在统一云雨雪风向后直接重新生产。按生产记录汇编，未执行视觉验收。'
(PREVIEWS / 'render_production_presets_final.json').write_text(json.dumps(presets, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
reports = {
    name: json.loads((PREVIEWS / ('render_production_' + name + '.json')).read_text(encoding='utf-8'))
    for name in ('keys', 'presets_final', 'walk', 'transitions')
}
videos = []
for job in ('walk', 'transitions'):
    for item in reports[job]['items']:
        videos.append(dict(item, production_report='render_production_' + job + '.json'))

inventory = {
    'source_blend': 'SkyTree_Master.blend',
    'blender_version': '4.3.2',
    'source_animation_fps': 24,
    'key_images': reports['keys']['items'],
    'preset_images': reports['presets_final']['items'],
    'videos': videos,
    'neutral_checkpoint_previews': {
        'source_blend': 'checkpoints/01_Complete_Form_Neutral.blend',
        'production_report': 'previews/neutral/production.json',
        'count': 6,
        'resolution': [960, 540],
    },
    'render_engine': 'CYCLES',
    'render_device': 'CPU',
    'production_conditions': 'production_conditions.json',
    'note': '按实际完成的渲染生产报告汇编，不是回读测试或验收报告。视频没有插帧。',
}
(ROOT / 'delivery_inventory.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

names = {
    'FirstPerson_Walk.mp4': '第一人称连续漫游',
    'DayNight_Cycle.mp4': '昼夜循环',
    'Seasons_Cycle.mp4': '四季渐变',
    'Special_Lights.mp4': '保守点灯重建',
}
rows = [
    '| 视频 | 尺寸 | 实际帧率 | 实际时长 | 实渲染帧数 | 生产耗时 |',
    '| --- | --- | --- | --- | --- | --- |',
]
for clip in videos:
    rows.append('| `%s` · %s | %d×%d | %g fps | %g 秒 | %d | %.3f 秒 |' % (
        clip['file'], names[clip['file']], clip['width'], clip['height'], clip['fps'],
        clip['duration_seconds'], clip['rendered_frames'], clip['production_seconds']))
section = '\n## 交付视频实际输出记录\n\n' + '\n'.join(rows)
section += '\n\n以上数值来自实际编码完成后的生产记录。各进程并行运行，表中耗时不能相加当作整项任务的墙钟耗时。完整明细见 `delivery_inventory.json` 与 `previews/render_production_walk.json`、`previews/render_production_transitions.json`。\n'
readme_path = ROOT / 'README.md'
readme = readme_path.read_text(encoding='utf-8').split('\n## 交付视频实际输出记录\n')[0]
readme_path.write_text(readme.rstrip() + '\n' + section, encoding='utf-8')

progress_path = ROOT / 'PROGRESS.md'
progress = progress_path.read_text(encoding='utf-8')
start = progress.index('视频预览制作中：') if '视频预览制作中：' in progress else -1
if start >= 0:
    end = progress.index('\n\n遵照用户要求', start)
    progress = progress[:start] + '四段视频预览已由主工程实际渲染并编码：第一人称连续漫游30秒、1280×720、8 fps，共240张实渲染帧；昼夜、四季、点灯分别约10.167秒、1280×720、6 fps，各61张实渲染帧。完整动画源仍以24 fps保存在工程中。生产采用Cycles CPU、4采样及温和FFmpeg空间／时间降噪，没有插帧。具体时长与耗时见 `delivery_inventory.json`。' + progress[end:]
if '\n## F ' in progress:
    progress = progress.split('\n## F ')[0]
progress += '''
## F 打包与公开交付

完整交付采用一个 `SkyTree_Blender_Complete.zip`，包含原生工程、GLB、离线查看器、构建与状态脚本、原始影视参考、阶段检查点、实际渲染图／视频和中文说明。`scripts/package_release.py` 生成两份内部清单，记录文件字节数与SHA-256；两份清单不对自身或彼此做循环哈希。ZIP的最终大小与SHA-256在外部同名`.sha256`文件及公开下载页提供。

发布工具实际返回的站点为：
https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site

ZIP下载入口为：
https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/downloads/SkyTree_Blender_Complete.zip

文件采用平台支持的R2整对象存储和公开Worker流式下载，主要交付保持一个完整ZIP，不使用分卷替代。包内说明在上传前冻结；最终上传结果、文件大小与ZIP哈希由公开下载页记录。原有参考素材站未修改。
'''
progress_path.write_text(progress, encoding='utf-8')

print(json.dumps({'key_images': len(inventory['key_images']), 'preset_images': len(inventory['preset_images']), 'videos': [{k: item[k] for k in ('file', 'duration_seconds', 'fps', 'rendered_frames')} for item in videos]}, ensure_ascii=False))
