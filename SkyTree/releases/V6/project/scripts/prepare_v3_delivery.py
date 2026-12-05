"""Assemble the actual V3 delivery after geometry repair, GLB export and previews.

This is a packaging/documentation entry point, not a Blender or QA process.
It never opens/saves Master, renders, imports a model, probes hardware or uploads.
This entry point was prepared while V3 was being repaired; run it only after
the actual-production inputs below have been written.

Required actual-production input files (package root):
    spatial_repairs_v3.json, export_stats_v3.json, native_scene_v3.json
Optional completed-media input:
    geometry_preview_production_v3.json

Run after the input reports and files are ready:
    python scripts/prepare_v3_delivery.py
Add --media-report previews_v3/another_report.json for more *V3* media.
Use --no-zip to write current docs/viewer/inventory only. The default also writes
../SkyTree_Blender_Complete.zip plus external .sha256 / release_metadata.json.
After the docs have been embedded in Master, --zip-only refreshes binary hashes
and packages without rewriting the README or touching the .blend.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from create_local_viewer import create_viewer

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAMES = {'SHA256SUMS.txt', 'file_manifest.json'}
MEDIA_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.mp4', '.webm', '.mov', '.mkv'}
MEDIA_CATEGORIES = ('geometry_views', 'key_images', 'detail_images', 'preset_images', 'videos')
LEGACY_METADATA = (
    'README.md', 'PROGRESS.md', 'delivery_inventory.json', 'production_conditions.json',
    'export_stats.json', 'build_stats.json', 'final_scene_stats.json', 'timeline_manifest.json',
    'presets.json', 'preset_actions_manifest.json', 'release_info.json',
    'file_manifest.json', 'SHA256SUMS.txt',
)


def dump(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read_json(path: Path, required: bool = True):
    if not path.exists():
        if required:
            raise FileNotFoundError(f'Required production report is not present: {path}')
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def first(data: dict, *paths, default=None):
    for path in paths:
        value = data
        for part in path.split('.'):
            if not isinstance(value, dict) or part not in value:
                value = None
                break
            value = value[part]
        if value is not None:
            return value
    return default


def display(value, fallback='未记录') -> str:
    if value is None or value == '':
        return fallback
    if isinstance(value, (list, dict)):
        value = json.dumps(value, ensure_ascii=False)
    return str(value).replace('|', '\\|').replace('\n', ' ')


def file_row(root: Path, path: Path) -> dict:
    return {'path': path.relative_to(root).as_posix(), 'size_bytes': path.stat().st_size, 'sha256': sha256(path)}


def path_in_package(root: Path, name: str | Path) -> Path:
    path = Path(name)
    path = (root / path).resolve() if not path.is_absolute() else path.resolve()
    path.relative_to(root)
    return path


def archive_recovered_history(root: Path) -> dict:
    """One-time archive of recovered V1 metadata/media, keeping references intact."""
    marker = root / 'history' / 'recovered_v1' / 'recovery_archive.json'
    if marker.exists():
        return read_json(marker)
    history = marker.parent
    history.mkdir(parents=True, exist_ok=True)
    archived = []
    for name in LEGACY_METADATA:
        source = root / name
        if source.is_file():
            shutil.copy2(source, history / name)
            archived.append(name)
    original_controls = root / 'scripts' / 'environment_controls.json'
    if original_controls.exists():
        shutil.copy2(original_controls, history / 'environment_controls.json')
        archived.append('scripts/environment_controls.json')
    # These paths are inherited from earlier releases. No old render is counted
    # as a current V3 image or video; moving avoids carrying duplicate copies.
    historical_media = []
    for name, release in (('previews', 'recovered_v1'), ('previews_v2', 'recovered_v2')):
        source = root / name
        if source.exists():
            destination = root / 'history' / release / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                raise FileExistsError(f'Historical destination already exists: {destination}')
            shutil.move(str(source), str(destination))
            historical_media.append(destination.relative_to(root).as_posix())
    note = (
        '# 历史恢复资料\n\n这些元数据来自恢复的 V1 包；其中的 24 fps、旧预设帧、对象数、\n'
        '导出大小和渲染清单只描述旧版本，不代表当前 V3。当前文件以根目录 README、\n'
        'native_scene_v3.json、export_stats_v3.json、spatial_repairs_v3.json 和\n'
        'delivery_inventory.json 为准。历史图片若有保留，位于 history 下，\n'
        '不能用作修补后的 V3 展示。影视参考本身仍保留原编号和来源。\n'
    )
    (history / 'README_HISTORY.md').write_text(note, encoding='utf-8')
    report = {'archived_metadata': archived, 'historical_media': historical_media,
              'scope': 'Recovered earlier release only, excluded from the current V3 media inventory'}
    dump(marker, report)
    return report


def native_fps(native: dict):
    fps = first(native, 'source_animation_fps', 'effective_fps', 'fps', 'render_fps',
                'render.fps', 'scene.fps', 'scene.render.fps', 'animation.fps')
    base = first(native, 'fps_base', 'render.fps_base', 'scene.render.fps_base', default=1)
    if isinstance(fps, (int, float)) and isinstance(base, (int, float)) and base:
        return fps / base
    return fps


def preset_frame_map(native: dict) -> dict:
    data = first(native, 'preset_frames', 'timeline.preset_frames', 'presets', default={})
    result = {}
    if isinstance(data, dict):
        for name, value in data.items():
            frame = value.get('frame') if isinstance(value, dict) else value
            if isinstance(frame, (int, float)):
                result[name] = frame
    elif isinstance(data, list):
        for value in data:
            if isinstance(value, dict) and value.get('name') and isinstance(value.get('frame'), (int, float)):
                result[value['name']] = value['frame']
    return result


def current_timeline(native: dict) -> dict:
    result = dict(first(native, 'timeline', 'animation.timeline', default={}) or {})
    result['release_version'] = 'V3'
    result['fps'] = native_fps(native)
    result['source_report'] = 'native_scene_v3.json'
    result['preset_frames'] = preset_frame_map(native)
    result['note'] = '从本次原生场景报告读取；没有按旧版帧数自行推测。'
    return result


def rewrite_current_control_documents(root: Path, native: dict) -> tuple[dict, dict]:
    timeline = current_timeline(native)
    frames = timeline['preset_frames']
    original = read_json(root / 'history' / 'recovered_v1' / 'presets.json', required=False)
    legacy_presets = original.get('presets', []) if isinstance(original, dict) else original
    native_presets = native.get('presets', [])
    observed = {}
    if isinstance(native_presets, list):
        observed = {p.get('name'): p for p in native_presets if isinstance(p, dict) and p.get('name')}
    elif isinstance(native_presets, dict):
        observed = {name: value for name, value in native_presets.items() if isinstance(value, dict)}
    rows = []
    for old in legacy_presets:
        name = old.get('name')
        current = observed.get(name, {})
        rows.append({
            'name': name, 'frame': frames.get(name),
            'parameters': current.get('parameters', old.get('parameters', {})),
            'parameter_source': 'native_scene_v3.json' if 'parameters' in current else '原版预设参数；本次保留环境系统，帧位置从原生场景报告读取',
            'evidence': old.get('evidence'),
            'native_action': current.get('native_action', old.get('native_action', 'ENV_PRESET__' + str(name))),
        })
    presets = {'release_version': 'V3', 'source_report': 'native_scene_v3.json', 'presets': rows,
               'note': 'frame=null 表示报告未提供位置；不能从 V1 帧号推定。参数可在 ENV_Control 和原生动作中编辑。'}
    dump(root / 'presets.json', presets)
    dump(root / 'timeline_manifest.json', timeline)
    dump(root / 'preset_actions_manifest.json', {
        'release_version': 'V3', 'source_report': 'native_scene_v3.json',
        'timeline_action': first(native, 'timeline_action', 'environment.timeline_action', default='ENV_Timeline_All_States'),
        'presets': [{'preset': p['name'], 'native_action': p['native_action'], 'frame': p['frame']} for p in rows],
        'actual_action_records': native.get('actions', native.get('preset_actions')),
        'note': '动作端点与漫游帧段以 native_scene_v3.json 为准；没有继承 V1 的 3241 端点。',
    })
    controls = read_json(root / 'history' / 'recovered_v1' / 'environment_controls.json', required=False)
    if controls:
        controls['release_version'] = 'V3'
        controls['presets'] = rows
        # Keep original implementation notes and ranges, but do not expose an
        # inherited timeline as current. Retain its exact original in history.
        for key in ('timeline', 'animation_ranges', 'frame_ranges', 'animation_segments'):
            if key in controls:
                controls[key] = timeline
        controls['native_timeline'] = timeline
        controls['timeline_authority'] = 'native_scene_v3.json'
        controls['demos'] = {name: timeline[name] for name in
                             ('day_night', 'seasons', 'special_lights', 'first_person_walk', 'rain_to_after')
                             if name in timeline}
        old_camera = controls.get('camera_rig', {})
        camera = {key: value for key, value in old_camera.items()
                  if key not in ('frames', 'duration_seconds', 'fps')}
        actual_walk = timeline.get('first_person_walk')
        if isinstance(actual_walk, dict):
            camera.update(actual_walk)
        elif actual_walk is not None:
            camera['frames'] = actual_walk
        controls['camera_rig'] = camera
        controls['native_preset_action_keyframes'] = first(native, 'preset_action_keyframes', 'environment.preset_action_keyframes')
        for key in ('bound_snow_objects', 'bound_wind_objects'):
            controls.pop(key, None)
        controls['parameter_schema_provenance'] = '原环境控制定义；V3 修补保留的环境系统。实际值以原生场景报告为准。'
        actual_controls = first(native, 'controls', 'environment_controls', 'environment.controls', 'parameters', default={})
        controls['actual_native_values'] = actual_controls
        dump(root / 'scripts' / 'environment_controls.json', controls)
    return presets, controls


def collect_media(root: Path, report_paths: list[Path], source_blend: str) -> tuple[dict, list]:
    inventory = {category: [] for category in MEDIA_CATEGORIES}
    skipped, seen = [], set()
    for report_path in report_paths:
        if not report_path.exists():
            continue
        report = read_json(report_path)
        report_rel = report_path.relative_to(root).as_posix()
        for item in report.get('items', []):
            raw_name = item.get('path') or item.get('file')
            if not raw_name or item.get('actual_blender_render', report.get('actual_blender_render')) is not True:
                skipped.append({'report': report_rel, 'file': raw_name, 'reason': 'Not explicitly recorded as an actual V3 Blender render'})
                continue
            if item.get('status') in ('pending', 'partial', 'failed', 'running'):
                skipped.append({'report': report_rel, 'file': raw_name, 'reason': item['status']})
                continue
            raw_path = Path(raw_name)
            candidates = [root / raw_path, root / 'previews_v3' / raw_path, report_path.parent / raw_path]
            if raw_path.is_absolute():
                candidates = [raw_path]
            path = None
            for candidate in candidates:
                candidate = candidate.resolve()
                try:
                    relative = candidate.relative_to(root)
                except ValueError:
                    continue
                if relative.parts[0] == 'previews_v3' and candidate.is_file() and candidate.stat().st_size > 0:
                    path = candidate
                    break
            if path is None or path.suffix.lower() not in MEDIA_EXTENSIONS:
                skipped.append({'report': report_rel, 'file': raw_name, 'reason': 'No corresponding completed media file under previews_v3/'})
                continue
            if not all(isinstance(item.get(k), (int, float)) and item[k] > 0 for k in ('width', 'height')):
                skipped.append({'report': report_rel, 'file': raw_name, 'reason': 'Actual image/video dimensions were not recorded'})
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            category = item.get('category', item.get('media_role', 'geometry_views'))
            if path.suffix.lower() in ('.mp4', '.mov', '.webm', '.mkv'):
                category = 'videos'
            if category not in MEDIA_CATEGORIES:
                category = 'geometry_views'
            row = dict(item)
            row.update(file_row(root, path))
            row.update({'file': path.name, 'release_version': 'V3', 'status': 'reported_complete',
                        'report_path': report_rel, 'source_blend': report.get('source_blend', source_blend),
                        'engine': item.get('engine', report.get('engine')), 'actual_blender_render': True})
            inventory[category].append(row)
    return inventory, skipped


def bullet_list(items, fallback='报告未列出额外说明。') -> str:
    if not items:
        return fallback
    if isinstance(items, dict):
        items = [f'{key}：{display(value)}' for key, value in items.items()]
    elif not isinstance(items, list):
        items = [items]
    return '\n'.join('- ' + display(item) for item in items)


def repair_summary(repairs: dict) -> list[str]:
    if repairs.get('changes'):
        return repairs['changes']
    result = []
    structure = repairs.get('structural', {})
    operations = structure.get('operations', [])
    wood = next((item for item in operations if 'joined_structural_objects' in item), {})
    entry = next((item for item in operations if 'entry_clear_width_m' in item), {})
    if wood:
        result.append(f"树干、根部和主要枝干的 {wood['joined_structural_objects']} 个原构件形成连续木体；为主要室内切出半径 {wood.get('room_clear_radius_m')} m 的空腔，整理根尖与院路关系。")
    if entry:
        result.append(f"入口采用有支撑的四级台阶、相连平台和有厚度的拱门内衬；门向外打开，记录净宽 {entry['entry_clear_width_m']} m，室内中央通道净宽 {entry.get('central_clear_lane_width_m')} m。")
    if structure.get('bay_clearance'):
        result.append(f"{len(structure['bay_clearance'])} 个上部树屋向外重新布置，以锚固斜撑、承托木块和后侧连接支承；其内部为小型空心观景壳体，不代表完整上层户型。")
    if repairs.get('windows'):
        result.append('四个地面圆窗按周圈实际树干表面定位整套外框，补上连接室内与外框的连续厚窗洞衬套；玻璃端面法线改为平面，保留原有材质和配色。')
    foliage = repairs.get('foliage', {})
    if foliage.get('new_solid_leaf_fans'):
        result.append(f"树冠在原有宽冠引导范围内重建为 {foliage['new_solid_leaf_fans']:,} 组有厚度的片叶，使用 {foliage.get('connected_local_branch_networks')} 组相连细枝支撑；替换不透明内冠泡状壳体和不连枝的末端叶团，保留原生风与季节控制。")
    interior = repairs.get('interior', {})
    if interior.get('operations'):
        result.append(f"室内 {interior.get('moved_object_count', '若干')} 个家具／附属对象按实际支撑面重新安放：沙发增设落地脚，书落在层板上，桌凳接地，纸张、茶壶、杯碟按桌面及承托面排列。")
    ground = repairs.get('ground', {})
    if ground.get('roads'):
        result.append(f"{len(ground['roads'])} 条主要道路修正表面朝向与地形接触；围栏调整为连贯布置，花盆、长椅和园艺车按地面落位，农舍增加坡地基础。")
    if repairs.get('road_junction'):
        result.append('入口平台与道路交汇处重建为贴合原地形的连续表面，清除重复顶面及交汇内部壁产生的接缝；保留道路轮廓与原有材质，来源对象映射随道路修补报告记录。')
    if repairs.get('road_surface_cleanup') or repairs.get('road_junction', {}).get('surface_cleanup'):
        result.append('道路表面的退化三角片与残留分裂法线一并整理，厚度沿世界 Z 方向直接构造，清除法线驱动厚度产生的碎片。')
    if ground.get('grass_grounded_count'):
        result.append(f"{ground['grass_grounded_count']:,} 组草丛接地，并调整 {len(ground.get('shrubs_relocated', []))} 组灌木与 {len(ground.get('grass_relocated', []))} 组草的位置，腾出道路、入口和物件周边空间。")
    return result


def repair_limitations(repairs: dict) -> list[str]:
    result = []
    for text in repairs.get('limitations', []):
        if isinstance(text, str) and text.startswith('Upper bays are'):
            text = '上部树屋是有结构支撑的空心观景壳体；没有把它们描述成官方室内平面或新增一套连续的上层行走系统。'
        elif isinstance(text, str) and text.startswith('Walk/Fly remains'):
            text = 'Walk／Fly 仍是视口导航，没有宣称实现游戏角色碰撞控制器。'
        elif isinstance(text, str) and text.startswith('Normal plant-leaf overlap'):
            text = '保留正常叶片相互遮叠、根部入土、木构接合和必要支撑接触；本次针对性修补不意味着所有表面对之间都不存在相交。'
        result.append(text)
    return result


def update_reference_addendum(root: Path, repairs: dict) -> None:
    """Retain original source entries; label V3 implementation changes explicitly."""
    path = root / 'reference_manifest.json'
    if not path.exists():
        return
    original = read_json(path)
    historical = root / 'history' / 'recovered_v1' / 'reference_manifest.json'
    if not historical.exists():
        shutil.copy2(path, historical)
    original['release_version'] = 'V3'
    original['v3_implementation_addendum'] = {
        'report': 'spatial_repairs_v3.json',
        'evidence_level': '空间推定',
        'source_policy': '影视原编号、作品、URL、时间码及分辨率保持原记录；本轮几何修补没有新增已核验原片证据。',
        'original_object_mapping_note': '原 components 中的 implemented_objects_or_controls 保留初版构建追溯；V3替换或合并的对象以本附录和实际修补报告为准，不能将旧对象名当作当前完整清单。',
        'current_components': [
            {'component': '连续根干与主枝、室内空腔', 'report_section': 'structural', 'reference_ids': ['FM001', 'FM002'], 'evidence_level': '空间推定', 'note': '影视形体语言保留；木体融合、隐藏连接和空腔尺度是工程重建。'},
            {'component': '有连接细枝与实体片叶的冠层', 'report_section': 'foliage', 'reference_ids': ['FM001', 'FM002'], 'evidence_level': '空间推定', 'note': '参考宽冠与片叶语言；完整三维枝叶支撑网络由本项目制作。'},
            {'component': '入口、上部树屋支承与窗洞衬套', 'report_section': 'structural/windows', 'reference_ids': ['FM001', 'A18'], 'evidence_level': '空间推定', 'note': '构件语言来自分开的电影/电视来源；支撑、后侧连接、门运动和连续洞壁不宣称官方结构。'},
            {'component': '家具支撑与中央通道', 'report_section': 'interior', 'reference_ids': ['A19', 'A20', 'A21'], 'evidence_level': '空间推定', 'note': '沿用对应版本家具语言；当前布局和物件接触关系为本项目补足。'},
            {'component': '道路接地、交汇表面、庭院物件与植被落位', 'report_section': 'ground/road_junction', 'reference_ids': ['FM001', 'FM009'], 'evidence_level': '空间推定', 'note': '保留环路/田野语言；接地厚度、交汇拼接、支撑和局部净空为工程设定。'},
        ],
        'actual_changes': repair_summary(repairs),
        'special_light_evidence': '依据剧情线索重建，具体灯光细节待原片核验。',
    }
    dump(path, original)


def create_readme(root: Path, repairs: dict, native: dict, export: dict, inventory: dict,
                  presets: dict, controls: dict, viewer_report: dict) -> str:
    fps = display(inventory['source_animation_fps'])
    engine = display(inventory['saved_render_engine'])
    version = display(inventory['blender_version'])
    changes = bullet_list(repair_summary(repairs))
    limits = bullet_list(repair_limitations(repairs), '本次几何修补报告没有另列限制；这不等于对全场景作了通用碰撞保证。')
    timeline = current_timeline(native)
    walk = timeline.get('first_person_walk', {})
    walk_frames = walk.get('frames', []) if isinstance(walk, dict) else []
    walk_summary = (f"{walk_frames[0]}—{walk_frames[1]} 帧，{display(walk.get('fps', inventory['source_animation_fps']))} fps，{display(walk.get('duration_seconds'))} 秒"
                    if len(walk_frames) == 2 else '见当前原生时间线报告')
    timeline_rows = []
    for name in ('first_person_walk', 'day_night', 'seasons', 'special_lights', 'rain_to_after'):
        value = timeline.get(name)
        if value is not None:
            frame_range = value.get('frames', []) if isinstance(value, dict) else value
            description = '—'.join(map(str, frame_range)) if isinstance(frame_range, list) else display(frame_range)
            if isinstance(value, dict) and value.get('duration_seconds') is not None:
                description += f"；{value['duration_seconds']:g} 秒"
            timeline_rows.append(f'| `{name}` | {description} |')
    timeline_table = ('| 动画 | 本次原生场景记录 |\n| --- | --- |\n' + '\n'.join(timeline_rows)) if timeline_rows else '精确帧范围见 `native_scene_v3.json`；当前报告未提供可自动排表的 timeline 字段。'
    preset_rows = '\n'.join(f"| `{p['name']}` | {display(p['frame'])} | {display(p.get('evidence'))} |" for p in presets['presets'])
    control_rows = '\n'.join(
        f"| `{name}` | {display(value.get('min'))}—{display(value.get('max'))} | {display(value.get('default'))} | {display(value.get('description'))} |"
        for name, value in controls.get('parameters', {}).items() if isinstance(value, dict)
    )
    media_rows = []
    for category in MEDIA_CATEGORIES:
        for item in inventory[category]:
            motion = f"{display(item.get('fps'))} fps / {display(item.get('duration_seconds'))} s / {display(item.get('rendered_frames'))} 实际帧" if category == 'videos' else '静帧'
            media_rows.append(f"| [{item['file']}]({item['path']}) | {display(item.get('camera'))} | {item['width']} × {item['height']} | {motion} | {display(item.get('engine'))} |")
    media_table = ('| 实际文件 | 相机 | 像素尺寸 | 时间信息 | 引擎 |\n| --- | --- | --- | --- | --- |\n' + '\n'.join(media_rows)) if media_rows else '本次包内尚无可纳入 V3 库存的新渲染；模型文件不以历史画面代替。'
    dependency_note = '打开已保存的 .blend、导入 .glb 或使用离线查看器，不需要安装本项目的构建依赖。'
    if repairs.get('road_junction'):
        dependencies = first(repairs['road_junction'], 'build.build_dependencies', 'build_dependencies', default={})
        module_path = root / 'scripts' / 'v3' / 'repair_road_junction.py'
        source_lines = module_path.read_text(encoding='utf-8').splitlines() if module_path.exists() else []
        install = next((line.split('Install:', 1)[1].strip() for line in source_lines if line.startswith('Install:')), None)
        dependency_note += '\n\n道路交汇修补使用系统 Python 的 Shapely 进行构建期平面分区；已保存网格是原生几何，运行时没有 Shapely 依赖。实际构建报告记录：`' + display(dependencies) + '`。'
        if install:
            dependency_note += '\n\n仅需重跑这一步几何构建时，脚本头列出的依赖安装命令为：\n\n```bash\n' + install + '\n```\n'
        dependency_note += '\n从包目录复现最终道路修补及导出的命令：\n\n```bash\nblender -b SkyTree_Master.blend -t 6 -P scripts/v3/apply_final_road_patch.py\n```\n\n该命令会修改并保存工程；正常打开成品无需执行。安装下载缓存不收入 ZIP。\n'
    return f'''# 天空树 · V3 空间修补交付

**本地查看构建模型：双击 [SkyTree_Local_Viewer.html](SkyTree_Local_Viewer.html)。单文件已内嵌本次实际导出的 GLB；完整编辑与天空、天气、四季、点灯、原生动画使用 [SkyTree_Master.blend](SkyTree_Master.blend)。**

本次版本：**V3**。制作报告记录的 Blender 版本：**{version}**；工程保存的渲染器：**{engine}**；原生动画时间基：**{fps} fps**。这些数值来自 `native_scene_v3.json`，不代表浏览器或任意电脑的实时帧率，也不等于已经生成相同分辨率／帧率的视频。

本轮围绕结构连接、入口通道、室内布局及地面关系进行修补。当前成品、修补记录与新画面以本目录的 V3 报告为准；恢复的旧报告和旧媒体明确放在 `history/`，不计作本次展示。

## 1. 打开成品

| 文件 | 用途 |
| --- | --- |
| `SkyTree_Master.blend` | 可编辑原生主工程；完整模型与已保存环境、灯光、季节、相机、动画以此为准 |
| `exports/SkyTree_Base.glb` | 本次真实导出的基础状态模型；保留三维几何与可兼容材质 |
| `SkyTree_Local_Viewer.html` | 内嵌实际 GLB 的单文件查看器，双击即可离线打开 |
| `viewer/index.html` | 同一套优化 WebGL 查看器的轻量版本；本地打开时点击“打开 GLB” |
| `viewer/viewer_template.html` | 可编辑的离线查看器源模板；通过脚本嵌入当前 GLB |
| `previews_v3/` | 本次模型产生的新画面；实际完成清单见下表和 `delivery_inventory.json` |
| `spatial_repairs_v3.json` | 结构、室内、地面修补、改变对象及保留限制 |
| `native_scene_v3.json`、`export_stats_v3.json` | 本次原生场景和实际导出生产记录 |
| `reference_manifest.json`、`references/` | 影视参考原编号、作品、来源、时间码、分辨率和证据等级 |
| `scripts/` | 构建历史、V3 修补以及当前查看器、文档和打包脚本 |
| `file_manifest.json`、`SHA256SUMS.txt` | 包内实际文件、字节数与 SHA-256 |

在 Blender 使用 **File > Open** 打开 `.blend`；按需用 **Append** 取用集合。GLB 使用 **File > Import > glTF 2.0** 导入。将视口切换到 **Rendered** 查看原生天空与灯光；Material Preview 要使用 Scene World / Scene Lights 才显示工程环境。

查看器提供拖动环绕、滚轮缩放、Shift／右键拖动平移、主树全景／入口／庭院视角和自动环绕。顶部 1×／1.5×／2× 控制画布像素倍率，右下角显示实际测量 FPS 与每帧绘制调用数。它保留恢复的 V2 实例化与材质批次优化；GLB 全部来自本次导出，未用替代几何。浏览器需支持 WebGL 2。

GLB 与浏览器采用可兼容材质及简化展示光照，不保存 Blender 世界天空、程序化节点、体积、季节控制或全部动画。查看器不提供角色碰撞。完整功能以 `.blend` 为准。

本次内嵌 GLB：**{viewer_report['glb_size_bytes']:,} 字节**，SHA-256：`{viewer_report['glb_sha256']}`。

## 2. V3 实际修补范围

{changes}

`spatial_repairs_v3.json` 分别保存 structural、foliage、interior、ground、windows 与 camera_route 的具体记录。修补是对可探索三维空间的工程重建；不可见背面、内部连接和尺寸不能据低清影视单目图宣称为官方设计。本次材质／配色是否改动，以报告 `materials_changed` 为准（记录：**{display(repairs.get('materials_changed'))}**）。

### 报告记录的限制

{limits}

## 3. 影视依据与特殊点灯

主版本为《摩尔庄园3：魔幻列车大冒险》。FM001 支持蓝青宽冠、粗干、树屋群、开阔草丘与环形道路的整体语言；其 550×327 的电影报道图片并非官方设计图，原图注没有独立写树名，正片时间码仍保留缺证。FM002 用于同电影叶片和粗枝语言，其与 FM001 的具体空间对应没有强行确认。

入口、家具与室内的 A18、A19—A21 等电视动画图像作为兼容构件语言；移入电影主形态后的门洞连接、室内布局和尺寸属于**空间推定**。A15 的另一入口、不同电视集数的课堂与院落保留来源区分。瀑布、列车、城堡、海岸与海岛不因同属作品就被摆到树旁。

`reference_manifest.json` 保留三类证据：**画面直接可见**、**空间推定**、**设计扩展**。四季、天气组合和展示动画属于扩展；自制几何与程序化材质是本项目制作。原包 52 张电影／电视资料及其原始 `sources.json` 保留在 `references/`；游戏素材不作依据。

特殊点灯继续标注：**“依据剧情线索重建，具体灯光细节待原片核验。”** 现有二手剧情线索不能证明灯具数量、颜色、点亮顺序、实体开花或枝叶形变。工程中灯具发光、同步照明与合成器辉光分别控制；本次几何修补没有新增“逐帧还原”声明。

## 4. 第一人称与原生动画

主相机为 `FP_Start`；入口、树下、室内与整体环境有独立观景机位。工程采用米制、Z 轴向上；约 1.6 m 眼高、约 65° 水平视角为工程初值，不能当作原作官方尺寸。`FP_Rig.eye_height_offset` 调整整体眼高；相机 Lens 调整视角。

**本次漫游：{walk_summary}。** 路线沿清出的院落环路前往入口，经台阶、平台进入主要室内，再返回院落；原生报告记录的水平路径长为 {display(walk.get('horizontal_path_length_m'))} m、移动期间平均速度为 {display(walk.get('average_moving_speed_m_per_second'))} m/s。路线动画保存在工程中；它不代表本次另有一段已渲染的同规格视频。

{timeline_table}

完整动画时间基为报告所列 **{fps} fps**；播放范围以本次 `timeline_manifest.json` 为准。已保存 `ENV_PRESET__<名称>` 动作可在 `ENV_Control` 的 Action Editor 中选用；选择 `ENV_Timeline_All_States` 返回环境变化时间线。相机动画与环境动作分开保存。动作精确端点见原生报告，不沿用历史 V1 帧号。

在 3D 视口使用 **View > Navigation > Walk Navigation / Fly Navigation**，或 F3 搜索命令；WASD 移动，鼠标转向，滚轮调速。重力和视点高度在 **Edit > Preferences > Navigation > Walk & Fly** 相关设置中调整。Walk／Fly 是视口导航，工程未实现通用游戏角色控制器；任意自由路线不能据此承诺墙体防穿透。

## 5. 十个预设与控制

| 预设 | 本次原生帧 | 依据 |
| --- | ---: | --- |
{preset_rows}

若帧位置显示“未记录”，请从动作名切换并参考原生报告；脚本不会把旧 24 fps 帧号写成当前位置。选择 `ENV_Control`，在 Object Properties > Custom Properties 编辑参数；已有动画时应插入关键帧，或先解除当前环境动作关联再手调。默认场景与已保存原生预设不依赖重新运行构建脚本。

| 参数 | 范围 | 原基准默认值 | 作用 |
| --- | --- | --- | --- |
{control_rows}

四季相位 0／1 春、0.25 夏、0.5 秋、0.75 冬，共用主树干、树屋、道路和地形。降雪量与积雪量独立；雨后湿润与降雨独立。雪层和屋顶降水排除是为当前场景制作的展示方案，不是对任意新增建筑自动生效的通用模拟。控制实际值以 `native_scene_v3.json` 与工程为准，原定义保留在 `scripts/environment_controls.json`。

## 6. 本次实际渲染与范围

{media_table}

此表只接纳 V3 生产报告明确记录为 `actual_blender_render=true`、且在 `previews_v3/` 有实际文件的完成项。尺寸、相机、引擎、动画帧数与时长按报告记录，不把 8K 设置或 60 fps 时间基当作对应媒体已交付。V1／V2 图片与视频若保留，只作为有标签的历史资料。

本次 `neutral_geometry_preview=true` 的图片使用临时中性表面与 Workbench 工作室照明，展示修补后的体积、连接和净空；它们没有替换 Master 的原有材质，也不表示完整天空、灯光、雾与季节效果。

| 本次原生工程／导出统计 | 实际记录 |
| --- | ---: |
| 原生工程对象总数 | {display(native.get('objects'))} |
| 原生网格对象数 | {display(native.get('mesh_objects'))} |
| 原生按实例计的网格多边形数 | {display(native.get('mesh_instance_polygons'))} |
| GLB 导出对象数 | {display(export.get('exported_objects'))} |
| GLB 共用网格／兼容材质数 | {display(export.get('unique_export_meshes'))} ／ {display(export.get('unique_export_materials'))} |
| GLB 实际字节数 | {viewer_report['glb_size_bytes']} |

工程和导出统计见 `native_scene_v3.json`、`export_stats_v3.json`。媒体的实际渲染耗时保留在生产 JSON；没有重新做硬件盘点，也没有给任意电脑许诺实时帧率。当前新预览数量：**{sum(len(inventory[k]) for k in MEDIA_CATEGORIES)}**。

## 7. 复现交付与文件完整性

本次修补以恢复的 V2 原生工程为输入，具体修改脚本在 `scripts/v3/`，完整修补报告记录其结果。继承的早期构建脚本保留其历史用途，不能直接把一次 V1 重建称为已经重现全部 V3 修补。

{dependency_note}

导出完成后，可单独重嵌查看器：

```bash
python scripts/create_local_viewer.py
```

在 V3 修补、场景、导出和新预览报告完成后，先生成当前说明与内嵌查看器：

```bash
python scripts/prepare_v3_delivery.py --no-zip
```

由主流程把说明写入 Master 并保存后，再封装完整 ZIP；此步骤只刷新二进制文件哈希和包内清单，不重写上述说明：

```bash
python scripts/prepare_v3_delivery.py --zip-only
```

打包脚本读取实际生产报告，不调用 Blender，不改变 Master，不生成替代效果图，不上传。Master 只嵌入说明、参考和生产报告；包含 Master 自身哈希的交付库存、文件清单与 SHA256SUMS 保留为外部文件，避免循环依赖。需要追加已完成媒体时在 `--no-zip` 阶段使用 `--media-report previews_v3/报告.json`；它们必须明确来自当前 V3。

完整 ZIP 命名为 `SkyTree_Blender_Complete.zip`。两份包内清单不对自身或彼此递归哈希；ZIP 自身大小和 SHA-256 写入压缩包外的 `release_metadata.json` 与同名 `.sha256`。保留全部核心模型、参考和必要依赖；渲染临时帧序列与 Python 缓存不作为依赖交付。公开站点上传由独立发布步骤完成，本生成器不会宣称文件已发布。
'''


def included(root: Path, path: Path, zip_path: Path) -> bool:
    if not path.is_file() or path.resolve() == zip_path.resolve():
        return False
    relative = path.relative_to(root)
    if any(part in ('__pycache__', '.git') for part in relative.parts):
        return False
    if any(part in ('pip_cache', 'pip-cache', '.pip-cache') for part in relative.parts):
        return False
    if any(relative.parts[index:index + 2] == ('.cache', 'pip') for index in range(len(relative.parts) - 1)):
        return False
    if path.name.endswith(('.blend1', '.blend2', '.pyc', '.tmp', '.part')):
        return False
    if any(part == 'frame_sequences' for part in relative.parts):
        return False
    return True


def write_manifests(root: Path, zip_path: Path) -> list[Path]:
    files = sorted((p for p in root.rglob('*') if included(root, p, zip_path)), key=lambda p: p.relative_to(root).as_posix())
    rows = [file_row(root, p) for p in files if p.relative_to(root).as_posix() not in MANIFEST_NAMES]
    dump(root / 'file_manifest.json', {
        'project': 'SkyTree Blender Complete', 'release_version': 'V3',
        'created_utc': datetime.now(timezone.utc).isoformat(), 'hash_algorithm': 'SHA-256',
        'manifest_hash_exclusions': sorted(MANIFEST_NAMES),
        'note': '两份根目录清单不对自身或彼此哈希。历史清单是普通历史文件。ZIP 的哈希在包外。',
        'file_count_excluding_manifests': len(rows),
        'total_bytes_excluding_manifests': sum(row['size_bytes'] for row in rows), 'files': rows,
    })
    (root / 'SHA256SUMS.txt').write_text(
        '# Root manifests exclude themselves and each other. ZIP hash is external.\n' +
        ''.join(row['sha256'] + '  ' + row['path'] + '\n' for row in rows), encoding='utf-8')
    return sorted(set(files) | {root / name for name in MANIFEST_NAMES}, key=lambda p: p.relative_to(root).as_posix())


def package_prepared_delivery(root: Path, zip_path: Path, inventory: dict) -> None:
    """Refresh hashes after the owner embeds docs in Master; never rewrite docs."""
    if inventory.get('release_version') != 'V3':
        raise ValueError('Run --no-zip to prepare V3 documentation before --zip-only.')
    models = [file_row(root, root / 'SkyTree_Master.blend'),
              file_row(root, root / 'exports' / 'SkyTree_Base.glb')]
    viewer = read_json(root / 'viewer' / 'embedded_model.json')
    if viewer.get('glb_sha256') != models[1]['sha256']:
        raise ValueError('GLB changed after viewer embedding. Run --no-zip again before packaging.')
    inventory['models'] = models
    inventory['offline_viewer'] = file_row(root, root / 'SkyTree_Local_Viewer.html')
    inventory['binary_metadata_refreshed_utc'] = datetime.now(timezone.utc).isoformat()
    inventory['hash_scope'] = 'Hashes describe packaged binaries after documentation embedding; no cyclic manifests are embedded in Master.'
    dump(root / 'delivery_inventory.json', inventory)
    dump(root / 'previews_v3' / 'inventory.json', inventory)
    files = write_manifests(root, zip_path)
    temporary = zip_path.with_name(zip_path.name + '.part')
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
        for path in files:
            archive.write(path, path.relative_to(root).as_posix())
    temporary.replace(zip_path)
    digest = sha256(zip_path)
    zip_path.with_name(zip_path.name + '.sha256').write_text(digest + '  ' + zip_path.name + '\n', encoding='utf-8')
    metadata = {
        'filename': zip_path.name, 'absolute_path': str(zip_path), 'release_version': 'V3',
        'size_bytes': zip_path.stat().st_size, 'sha256': digest, 'files_in_zip': len(files),
        'blender': inventory['blender_version'], 'source_animation_fps': inventory['source_animation_fps'],
        'native_scene_report': inventory['native_scene_report'], 'prepared_utc': datetime.now(timezone.utc).isoformat(),
        'local_viewer': str(root / 'SkyTree_Local_Viewer.html'),
        'preview_count': sum(len(inventory[name]) for name in MEDIA_CATEGORIES),
        'publication_status': 'not_published_by_this_script',
    }
    dump(zip_path.parent / 'release_metadata.json', metadata)
    print(json.dumps(metadata, ensure_ascii=False), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=ROOT)
    parser.add_argument('--repairs', default='spatial_repairs_v3.json')
    parser.add_argument('--scene', default='native_scene_v3.json')
    parser.add_argument('--export', dest='export_report', default='export_stats_v3.json')
    parser.add_argument('--media-report', action='append', default=[])
    parser.add_argument('--zip', dest='zip_path', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--no-zip', action='store_true')
    mode.add_argument('--zip-only', action='store_true')
    args = parser.parse_args()
    root = args.package.resolve()
    zip_path = args.zip_path.resolve() if args.zip_path else root.parent / 'SkyTree_Blender_Complete.zip'
    if zip_path.is_relative_to(root):
        raise ValueError('Write the complete ZIP outside the package directory to avoid recursive inclusion.')
    if args.zip_only:
        package_prepared_delivery(root, zip_path, read_json(root / 'delivery_inventory.json'))
        return
    repairs_path = path_in_package(root, args.repairs)
    native_path = path_in_package(root, args.scene)
    export_path = path_in_package(root, args.export_report)
    repairs, native, export = (read_json(p) for p in (repairs_path, native_path, export_path))
    # Required deliverables are opened only as binary files for embedding/hashes.
    # Master is never opened by Blender and never edited by this entry point.
    master = root / 'SkyTree_Master.blend'
    glb = root / 'exports' / 'SkyTree_Base.glb'
    for path in (master, glb, root / 'viewer' / 'viewer_template.html'):
        if not path.is_file():
            raise FileNotFoundError(f'Actual deliverable input is missing: {path}')
    history = archive_recovered_history(root)
    viewer = create_viewer(root / 'viewer' / 'viewer_template.html', glb,
                           root / 'SkyTree_Local_Viewer.html', root / 'viewer' / 'embedded_model.json')
    presets, controls = rewrite_current_control_documents(root, native)
    update_reference_addendum(root, repairs)
    report_paths = [root / 'geometry_preview_production_v3.json']
    report_paths.extend(path_in_package(root, name) for name in args.media_report)
    media, skipped = collect_media(root, report_paths, 'SkyTree_Master.blend')
    now = datetime.now(timezone.utc).isoformat()
    inventory = {
        'release_version': 'V3', 'updated_utc': now, 'source_blend': 'SkyTree_Master.blend',
        'blender_version': first(native, 'blender_version', 'version_string', default=export.get('blender_version')),
        'saved_render_engine': first(native, 'render_engine', 'saved_render_engine', 'engine', 'render.engine', 'scene.render.engine'),
        'source_animation_fps': native_fps(native),
        'geometry_repair_report': repairs_path.relative_to(root).as_posix(),
        'native_scene_report': native_path.relative_to(root).as_posix(),
        'export_report': export_path.relative_to(root).as_posix(),
        'models': [file_row(root, path) for path in (master, glb)],
        'offline_viewer': file_row(root, root / 'SkyTree_Local_Viewer.html'),
        'historical_media': history['historical_media'],
        'media_not_counted': skipped,
        'media_policy': 'Only current V3 production items explicitly marked actual_blender_render=true; historical media excluded.',
        **media,
    }
    dump(root / 'delivery_inventory.json', inventory)
    dump(root / 'previews_v3' / 'inventory.json', inventory)
    dump(root / 'production_conditions.json', {
        'release_version': 'V3', 'source_animation_fps': inventory['source_animation_fps'],
        'blender_version': inventory['blender_version'], 'saved_render_engine': inventory['saved_render_engine'],
        'native_scene_report': inventory['native_scene_report'], 'export_report': inventory['export_report'],
        'production_reports': [p.relative_to(root).as_posix() for p in report_paths if p.exists()],
        'current_media': media,
        'note': '直接读取本次生产报告；历史硬件/耗时只在 history，未重新盘点或外推设备性能。',
    })
    # The familiar alias points to the actual V3 export report. Old export
    # numbers have already been copied into the labelled history directory.
    dump(root / 'export_stats.json', {'release_version': 'V3', 'source_report': inventory['export_report'], **export})
    for compatibility_name in ('build_stats.json', 'final_scene_stats.json'):
        dump(root / compatibility_name, {
            'release_version': 'V3', 'source_report': inventory['native_scene_report'],
            'actual_native_scene_report': native,
            'historical_report': 'history/recovered_v1/' + compatibility_name,
            'note': '当前场景数据来自 V3 原生报告；旧构建耗时和对象数仅保留在明确标注的历史文件。',
        })
    dump(root / 'release_info.json', {
        'project': '天空树 Blender 影视参考空间重建', 'release_version': 'V3', 'prepared_utc': now,
        'primary_archive': 'SkyTree_Blender_Complete.zip', 'default_local_view': 'SkyTree_Local_Viewer.html',
        'publication_status': 'This packaging script does not publish; public addresses are supplied by the actual publishing step.',
        'references_preserved': True, 'geometry_repair_report': inventory['geometry_repair_report'],
    })
    (root / 'README.md').write_text(create_readme(root, repairs, native, export, inventory, presets, controls, viewer), encoding='utf-8')
    (root / 'history' / 'README.md').write_text(
        '# 历史版本资料\n\n恢复的 V1 元数据与早期画面只描述历史版本；修补后 V3 的实际媒体仅列于根目录 delivery_inventory.json。\n'
        'checkpoints 中早期 .blend 仍保留其原有名字和阶段用途。原 V2 单文件查看器代码的恢复来源见 viewer/recovery_manifest.json。\n', encoding='utf-8')
    (root / 'PROGRESS.md').write_text(
        '# V3 交付记录\n\n' + now + '\n\n' + bullet_list(repair_summary(repairs)) + '\n\n'
        '本轮实际模型、导出和新预览见 delivery_inventory.json。此记录由生产报告汇编，未执行额外环境盘点、渲染或发布。\n', encoding='utf-8')
    files = write_manifests(root, zip_path)
    if args.no_zip:
        print(json.dumps({'status': 'prepared', 'release_version': 'V3', 'package': str(root),
                          'files': len(files), 'zip_written': False}, ensure_ascii=False), flush=True)
        return
    package_prepared_delivery(root, zip_path, inventory)


if __name__ == '__main__':
    main()
