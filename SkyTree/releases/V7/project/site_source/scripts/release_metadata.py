"""Shared, dependency-free data construction for live and bundled SkyTree sites.

Local mode deliberately omits the current ZIP hash/size and file-manifest hashes.
The final archive cannot contain its own final hash. Live metadata is generated
outside package/site_source after final packaging; it must never be copied back.
"""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

NAMES = {'Film_Base':'改編基準','Spring_Morning':'春日清晨','Summer_Day':'盛夏白昼',
         'Autumn_Sunset':'秋日落照','Winter_Snow':'冬季积雪','Clear_Night':'晴朗夜色',
         'Cloudy_Day':'多云白昼','Mist_Morning':'薄雾清晨','Rain_After':'小雨与雨后','Film_LightsOn':'整冠金黃'}
MEDIA_CATEGORIES = ('geometry_views','key_images','detail_images','preset_images','videos')


def read_json(path: Path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else ({} if default is None else default)


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def normalize_version(version: str) -> str:
    if not re.fullmatch(r'[vV][1-9][0-9]*', str(version)):
        raise ValueError('Release version must have the form V4.')
    return str(version).upper()


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4*1024*1024), b''):
            result.update(block)
    return result.hexdigest()


def package_path(package: Path, relative: str) -> Path:
    path = (package / relative).resolve()
    path.relative_to(package.resolve())
    return path


def release_notes(package: Path, site: Path, version: str, override: Path | None = None) -> dict:
    slug = version.lower()
    base = read_json(site/'releases'/'notes'/f'{slug}.json')
    actual = read_json(override) if override else read_json(package/f'release_notes_{slug}.json')
    if actual:
        original_issues = {row['id']: row for row in base.get('issues', []) if row.get('id')}
        for row in actual.get('issues', []):
            if row.get('id'):
                original_issues[row['id']] = {**original_issues.get(row['id'], {}), **row}
        base.update({key: value for key, value in actual.items() if key != 'issues'})
        base['issues'] = list(original_issues.values())
    base.setdefault('schema_version', '1.0')
    base['version'] = version
    base.setdefault('status', 'in_preparation')
    base.setdefault('changes', [])
    base.setdefault('known_limitations', [])
    return base


def history_records(site: Path) -> list[dict]:
    return [read_json(path) for path in sorted((site/'releases'/'history').glob('v*.json'), reverse=True)]


def current_inventory(package: Path, version: str) -> tuple[dict, bool]:
    inventory = read_json(package/'delivery_inventory.json')
    return inventory, str(inventory.get('release_version', '')).upper() == version


def asset(package: Path, relative: str, version: str, alias: str, mode: str) -> dict:
    path = package_path(package, relative)
    filename = Path(relative).name
    result = {'url': f'/releases/{version.lower()}/{filename}', 'latest_url': alias,
              'package_path': relative, 'available': path.is_file(), 'status': 'prepared' if path.is_file() else 'pending'}
    if path.is_file():
        if mode == 'live':
            result.update(size_bytes=path.stat().st_size, sha256=digest(path))
        else:
            # These routes are reconstructed from local package files. Omitting
            # hashes/sizes prevents metadata -> manifest -> metadata recursion.
            result.update(local_copy=True, metadata_source='local package file at request time')
    return result


def actual_media(package: Path, inventory: dict, version: str) -> tuple[list, list]:
    images, videos = [], []
    seen = set()
    slug = version.lower()
    # Production may contain intermediate study runs. Only the actual final
    # Master's completed items may become current release/gallery media.
    final_source=digest(package/'SkyTree_Master.blend') if int(version[1:])>=6 and (package/'SkyTree_Master.blend').is_file() else None
    for category in MEDIA_CATEGORIES:
        for item in inventory.get(category, []):
            if str(item.get('release_version', '')).upper() != version:
                continue
            if item.get('status') not in ('reported_complete','complete') or item.get('actual_blender_render') is not True:
                continue
            if final_source and item.get('source_sha256')!=final_source:
                continue
            relative = item.get('path', '')
            path = Path(relative)
            if not path.parts or path.parts[0] != 'previews_'+slug or '..' in path.parts or path.is_absolute():
                continue
            # A derived display copy belongs to its full render; it is not an
            # additional 8K rendering or a separate gallery completion count.
            if path.stem == 'SkyTree_'+version+'_8K_Structure_Thumbnail' or item.get('is_thumbnail'):
                continue
            if not package_path(package, relative).is_file() or not item.get('width') or not item.get('height'):
                continue
            if relative in seen:
                continue
            seen.add(relative)
            suffix = '/'.join(path.parts[1:])
            row = dict(item)
            row.update(package_path=relative, path=f'/releases/{slug}/previews/{suffix}',
                       latest_url=f'/previews/{slug}/{suffix}', original_url=f'/releases/{slug}/previews/{suffix}',
                       available=True, status='prepared', name=item.get('label') or item.get('name') or item.get('camera') or path.stem)
            row['neutral_geometry_preview'] = bool(item.get('neutral_geometry_preview') or path.stem.startswith('neutral_'))
            row['display_kind'] = '中性结构视图' if row['neutral_geometry_preview'] else '当前工程实际渲染'
            if (item.get('native_surface_filter') or {}).get('method')=='NATIVE_BILATERAL_GUIDED':
                row['display_kind']='Blender 實際渲染 · 原生雙邊濾波'
                row['surface_filter_note']='Diffuse Color / Normal 導引的非神經雙邊濾波；不使用 OIDN、OptiX 或 AI 生成補畫。'
            is_workbench_structure = path.stem == 'SkyTree_'+version+'_8K_Structure' and item.get('engine') in ('BLENDER_WORKBENCH','WORKBENCH')
            if is_workbench_structure:
                row['display_kind'] = 'Workbench 结构预览'
                row['physical_lighting_demonstration'] = False
            thumbnail_path = item.get('thumbnail_path')
            if is_workbench_structure and not thumbnail_path:
                thumbnail_path = path.with_name('SkyTree_'+version+'_8K_Structure_Thumbnail.png').as_posix()
            if thumbnail_path:
                thumb = Path(thumbnail_path)
                if thumb.parts and thumb.parts[0] == 'previews_'+slug and package_path(package, thumb.as_posix()).is_file():
                    row['thumbnail_url'] = f'/releases/{slug}/previews/'+'/'.join(thumb.parts[1:])
                    row['thumbnail_package_path'] = thumb.as_posix()
                    if is_workbench_structure:
                        row['thumbnail_role'] = 'Downscaled from the completed actual full-resolution Workbench structure render.'
            if category == 'videos' or path.suffix.lower() in ('.mp4','.webm','.mov'):
                row['title'] = item.get('display_label') or item.get('label') or path.stem
                videos.append(row)
            else:
                images.append(row)
    images.sort(key=lambda row: row.get('file', row['package_path']))
    return images, videos


def build_data(package: Path, site: Path, version='V7', zip_metadata: dict | None = None,
               mode='local', notes_override: Path | None = None, historical_archives_ready=False) -> dict:
    version = normalize_version(version)
    slug = version.lower()
    inventory, current = current_inventory(package, version)
    notes = release_notes(package, site, version, notes_override)
    for issue in notes.get('issues', []):
        converted = []
        for evidence in issue.get('evidence', []):
            if not isinstance(evidence, dict):
                evidence = {'label':str(evidence)}
            entry = dict(evidence)
            raw = entry.get('path') or entry.get('report')
            if raw and not str(raw).startswith(('https://','http://','/releases/','/downloads/')):
                try:
                    source = package_path(package, str(raw))
                    relative = source.relative_to(package.resolve()).as_posix()
                    if source.is_file():
                        entry.update(package_path=relative, path=f'/releases/{slug}/evidence/{relative}', available=True)
                    else:
                        entry.pop('path', None)
                        entry['available'] = False
                except ValueError:
                    entry.pop('path', None)
                    entry['available'] = False
            converted.append(entry)
        issue['evidence'] = converted
    native = read_json(package/(inventory.get('native_scene_report') or f'native_scene_{slug}.json')) if current else {}
    export = read_json(package/(inventory.get('export_report') or f'export_stats_{slug}.json')) if current else {}
    preset_data = read_json(package/'presets.json') if current else {}
    presets = preset_data.get('presets', []) if isinstance(preset_data, dict) else preset_data
    walk = copy.deepcopy(native.get('timeline', {}).get('first_person_walk', {}))
    if not walk and native.get('walk_frames'):
        walk = {'frames':native['walk_frames'],'duration_seconds':native.get('walk_seconds')}
    images, videos = actual_media(package, inventory, version) if current else ([], [])
    files = {}
    definitions = (
        ('blend','SkyTree_Master.blend','/downloads/SkyTree_Master.blend'),
        ('glb','exports/SkyTree_Base.glb','/exports/SkyTree_Base.glb'),
        ('glb_mobile','exports/SkyTree_Mobile.glb','/exports/SkyTree_Mobile.glb'),
        ('glb_standard','exports/SkyTree_Standard.glb','/exports/SkyTree_Standard.glb'),
        ('glb_high','exports/SkyTree_High.glb','/exports/SkyTree_High.glb'),
        ('glb_ultra','exports/SkyTree_Ultra.glb','/exports/SkyTree_Ultra.glb'),
        ('runtime_navigation','runtime/navigation.json','/runtime/navigation.json'),
        ('runtime_manifest','runtime/runtime_manifest.json','/runtime/runtime_manifest.json'),
        ('offline_viewer','SkyTree_Local_Viewer.html','/downloads/SkyTree_Local_Viewer.html'),
        ('demo','site_source/demo.html','/downloads/demo.html'),
        ('readme','README.md','/downloads/README.md'),
        ('manifest','file_manifest.json','/downloads/file_manifest.json'),
        ('inventory','delivery_inventory.json','/downloads/delivery_inventory.json'),
        ('reference_manifest','reference_manifest.json','/downloads/reference_manifest.json'),
        ('source_manifest','site_source/source_manifest.json','/downloads/source_manifest.json'),
        ('source_readme','site_source/README_RECONSTRUCTION.md','/downloads/README_RECONSTRUCTION.md'),
        ('repair_report',inventory.get('geometry_repair_report') or f'spatial_repairs_{slug}.json',f'/downloads/spatial_repairs_{slug}.json'),
        ('native_scene_report',inventory.get('native_scene_report') or f'native_scene_{slug}.json',f'/downloads/native_scene_{slug}.json'),
        ('export_report',inventory.get('export_report') or f'export_stats_{slug}.json',f'/downloads/export_stats_{slug}.json'),
        ('geometry_report',f'render_production_{slug}.json' if (package/f'render_production_{slug}.json').is_file() else f'geometry_preview_production_{slug}.json',f'/downloads/render_production_{slug}.json'),
    )
    if current:
        for key, relative, alias in definitions:
            files[key] = asset(package, relative, version, alias, mode)
    runtime_manifest = read_json(package/'runtime/runtime_manifest.json')
    runtime_assets, runtime_tiers = [], []
    if current and runtime_manifest.get('version') == version:
        for tier, config in runtime_manifest.get('qualities', {}).items():
            items = []
            for zone, entry in config.get('zones', {}).items():
                relative = str(entry.get('url','')).lstrip('/')
                if not relative.startswith('runtime/'+tier+'/'):
                    continue
                path = package_path(package, relative)
                if not path.is_file():
                    continue
                row = {'tier':tier,'zone':zone,'url':f'/releases/{slug}/'+relative,
                       'latest_url':'/'+relative,'package_path':relative,'available':True,
                       'size_bytes':path.stat().st_size,'triangles':entry.get('triangles'),'bounds':entry.get('bounds')}
                if mode == 'live':
                    row['sha256'] = digest(path)
                runtime_assets.append(row)
                items.append(row)
            runtime_tiers.append({'id':tier,'label':config.get('label',tier),'zones':len(items),
                                  'size_bytes':sum(row['size_bytes'] for row in items),
                                  'triangles':sum(row.get('triangles') or 0 for row in items),
                                  'available':len(items)==4,'leaf_instances':config.get('leaf_instances'),'texture_resolution':config.get('surface_texture_resolution'),'detail_tier':config.get('detail_tier'),'coverage':config.get('leaf_coverage')})
    files['zip'] = {'url':f'/releases/{slug}/SkyTree_Blender_Complete.zip',
                    'latest_url':'/downloads/SkyTree_Blender_Complete.zip', 'available':False, 'status':'pending'}
    files['zip_sha256'] = {'url':f'/releases/{slug}/SkyTree_Blender_Complete.zip.sha256',
                           'latest_url':'/downloads/SkyTree_Blender_Complete.zip.sha256','available':False}
    if zip_metadata:
        if str(zip_metadata.get('release_version', '')).upper() != version:
            raise ValueError('The archive metadata belongs to a different release.')
        files['zip'].update({key:zip_metadata[key] for key in ('size_bytes','sha256','files_in_zip')})
        files['zip'].update(available=True,status='prepared' if mode=='live' else 'local_external_archive')
        files['zip_sha256'].update(available=True,status='prepared' if mode=='live' else 'local_external_archive')
    source_manifest = read_json(package/'site_source'/'source_manifest.json')
    bundled = bool(current and (package/'site_source'/'demo.html').is_file() and source_manifest.get('release_version') == version)
    if bundled:
        for issue in notes.get('issues', []):
            if issue.get('id') == 'SITE-01':
                if issue.get('status') not in ('fixed','resolved','implemented'):
                    issue['status'] = 'implemented'
                if not issue.get('evidence'):
                    issue['evidence'] = [{'label':'源码文件清单','path':f'/releases/{slug}/source_manifest.json'},
                                         {'label':'重建说明','path':f'/releases/{slug}/README_RECONSTRUCTION.md'}]
    # Never auto-close geometry issues on the basis of successful ZIP creation.
    highlights = []
    for issue in notes.get('issues', []):
        highlights.append({'label':issue.get('id',''), 'title':issue.get('title',''),
                           'description': issue.get('fix') if issue.get('status') in ('implemented','resolved','fixed','partial') and issue.get('fix')
                           else issue.get('problem') or '本轮报告待补充。'})
    if not highlights:
        highlights = [{'label':'当前版本','title':notes.get('title',version),'description':notes.get('summary','')}]
    artifact = copy.deepcopy(files['zip'])
    artifact['filename'] = 'SkyTree_Blender_Complete.zip'
    release = {**notes,'artifact':artifact,'media_count':len(images),'video_count':len(videos),
               'source_included':bundled,'source_file_count':source_manifest.get('file_count'),
               'source_model_version':version if current else None,
               'release_manifest_url':f'/releases/{slug}/release.json',
               'status':'packaged' if zip_metadata and mode=='live' else ('prepared' if current else 'in_preparation')}
    release['local_reconstruction'] = mode == 'local'
    history = history_records(site)
    for entry in history:
        entry['historical'] = True
        historical_file = entry.get('artifact', {}).get('package_path')
        local_historical = bool(historical_file and package_path(package,historical_file).is_file())
        if entry.get('published') and entry.get('artifact', {}).get('requires_network'):
            entry.setdefault('artifact', {}).update(available=True,status='published_external_history')
        elif historical_archives_ready and mode == 'live' and local_historical:
            entry.setdefault('artifact', {}).update(available=True,status='prepared')
        elif local_historical and mode == 'local':
            entry.setdefault('artifact', {}).update(available=True,status='local_historical_archive',local_copy=True)
        else:
            entry.setdefault('artifact', {}).update(available=False,status='historical_archive_external')
    catalog = {'schema_version':'1.0','current_version':version,'updated':datetime.now(timezone.utc).isoformat(),
               'releases':[release]+history,
               'scope_note':'问题记录描述具体对象和实现范围；不从局部结论推断全场景零碰撞。',
               'self_hash_policy':'Current archive size/hash is supplied after packaging; bundled local metadata omits them.'}
    neutral = bool(images and all(row.get('neutral_geometry_preview') for row in images))
    # V5 leads with its actual authored colour/lighting. Workbench geometry
    # remains a clearly labelled fallback and never overrides the beauty view.
    structure_hero = next((row for row in images if Path(row['package_path']).stem == 'SkyTree_'+version+'_8K_Structure'
                 and row.get('engine') in ('BLENDER_WORKBENCH','WORKBENCH') and row.get('thumbnail_url')
                 and row.get('width') == 7680 and row.get('height') == 4320), None)
    beauty_hero = next((row for row in images if (Path(row['package_path']).stem == '04_Environment_Overview'
                       or row.get('camera') in ('V5_Overview','V6_Overview','V7_Overview')) and not row.get('neutral_geometry_preview')
                       and row.get('engine') not in ('BLENDER_WORKBENCH','WORKBENCH')), None)
    production_hero = next((row for row in images if Path(row['package_path']).stem == '00_Production_Hero'
                           and not row.get('neutral_geometry_preview')), None)
    hero = (beauty_hero or production_hero or structure_hero) if int(version[1:])>=5 else (structure_hero or beauty_hero or production_hero)
    hero = hero or next((row for row in images if Path(row['package_path']).stem == 'neutral_front'), None)
    hero = hero or (images[0] if images else None)
    data = {
        'release_version':version,'release_date':notes.get('released_date'),'release_timezone':notes.get('release_timezone','America/Los_Angeles'),
        'updated':catalog['updated'],'generation_stage':'packaged' if zip_metadata else ('local_reconstruction' if current else 'in_preparation'),
        'blender_version':inventory.get('blender_version') if current else None,
        'source_animation_fps':inventory.get('source_animation_fps',native.get('fps')) if current else None,
        'render_engine_saved':inventory.get('saved_render_engine',native.get('render_engine')) if current else None,
        'preview_renderers':sorted({row['engine'] for row in images+videos if row.get('engine')}),
        'hero':hero['path'] if hero else None,'geometry_views':images,'videos':videos,
        'runtime_assets':runtime_assets,'runtime':{'version':runtime_manifest.get('version'),
            'tiers':runtime_tiers,'offline_quality':'mobile','online_defaults':{'mobile':'mobile','desktop':'standard'},
            'navigation_available':bool(runtime_manifest.get('navigation',{}).get('enabled'))},
        'native_walk':walk,
        'presets':[{'id':row['name'],'zh':NAMES.get(row['name'],row['name']),'frame':row.get('frame'),'description':row.get('evidence')} for row in presets],
        'repair_highlights':highlights,'files':files,'release_catalog':catalog,
        'geometry_statistics':{key:native.get(key) for key in ('objects','mesh_objects','mesh_instance_polygons')},
        'export_statistics':{key:export.get(key) for key in ('exported_objects','unique_export_meshes','unique_export_materials','file_size_bytes')},
        'all_current_views_neutral':neutral,
        'source_bundle':{'included':bundled,'path_in_zip':'site_source/','file_count':source_manifest.get('file_count'),'standalone_demo':'site_source/demo.html'},
        'special_note':'整冠金黃是本輪創作狀態，不是已核驗的原片逐幀還原。原電影點燈細節仍待原片核驗。',
        'current_media_policy':'Only explicitly completed actual renders from this version; historical images are never presented as current geometry.',
        'release_note':f'{version} · 当前 {len(images)} 张实际视图、{len(videos)} 段本次视频。问题范围与网站源码交付记录见 Release 区。',
    }
    if mode == 'local':
        data['local_reconstruction'] = True
        data['external_current_archive'] = bool(zip_metadata)
        data['release_note'] += ' 当前 ZIP 的最终哈希由封装后的外部发布元数据提供，不递归写入包内。'
    return data
