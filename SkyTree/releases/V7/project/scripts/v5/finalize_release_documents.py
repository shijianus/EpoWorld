"""Describe completed production artifacts before packaging; never renders or benchmarks.

Run from the package root after the media queue. This reads the actual production
ledger and produces the final Chinese media table without treating plans as files.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main():
    report = json.loads((ROOT / 'render_production_v5.json').read_text())
    items = [row for row in report['items']
             if row.get('status') == 'reported_complete'
             and row.get('actual_blender_render')
             and (ROOT / row['file']).is_file()]
    engines = {'CYCLES': 'Cycles', 'BLENDER_EEVEE_NEXT': 'Eevee', 'BLENDER_WORKBENCH': 'Workbench'}
    table = ['<!--V5_MEDIA_TABLE_START-->',
             '| 已生成檔案 | 實際輸出 | 製作方式 |',
             '|---|---|---|']
    for row in items:
        path = Path(row['file'])
        spec = f"{row['width']}×{row['height']}"
        if row.get('media_type') == 'video':
            spec += f"，{row['duration_seconds']:g} 秒，{row['fps']} fps，{row['rendered_frames']} 張獨立渲染畫面"
        method = engines.get(row.get('engine'), row.get('engine', '原生 Blender'))
        if row.get('downscaled_thumbnail'):
            method = '由已生成原生 8K 圖縮小的展示縮圖'
        elif method == 'Workbench':
            method += ' 材質色／結構展示，無完整世界光照'
        else:
            method += f"，{row.get('render_samples', row.get('samples', '?'))} 樣本"
            if row.get('native_compositor_finish'):
                method += '，原生漫畫合成'
        table.append(f"| [{path.name}]({row['file']}) | {spec} | {method} |")
    table += ['<!--V5_MEDIA_TABLE_END-->']
    text = (ROOT / 'README.md').read_text()
    replacement = '\n'.join(table)
    if '<!--V5_MEDIA_TABLE-->' in text:
        text = text.replace('<!--V5_MEDIA_TABLE-->', replacement)
    elif '<!--V5_MEDIA_TABLE_START-->' in text:
        start = text.index('<!--V5_MEDIA_TABLE_START-->')
        end = text.index('<!--V5_MEDIA_TABLE_END-->') + len('<!--V5_MEDIA_TABLE_END-->')
        text = text[:start] + replacement + text[end:]
    (ROOT / 'README.md').write_text(text)
    summary = {
        'release_version': 'V5',
        'date': '2026-11-30', 'timezone': 'America/Los_Angeles',
        'source_report': 'render_production_v5.json',
        'source_blend_sha256': sorted({r['source_sha256'] for r in items}),
        'completed_media_count': len(items),
        'main_1080p_keys': [r['file'] for r in items if r.get('main_delivery_key')],
        'preset_comparisons': [r['file'] for r in items if r.get('kind') == 'preset'],
        'videos': [{k:r[k] for k in ('file','engine','width','height','duration_seconds','fps','rendered_frames','sourceframe_range','playback_source_phase_speed') if k in r}
                   for r in items if r.get('media_type') == 'video'],
        'native_8k_stills': [r['file'] for r in items if r.get('width') == 7680 and r.get('height') == 4320],
        'production_scope': 'Actual Blender output; not a hardware FPS benchmark, no AI image generation or frame interpolation.',
        'highest_recorded_process_rss_mib': max((r.get('peak_process_rss_mib', 0) for r in items), default=0),
    }
    write_json(ROOT / 'reports/v5/completed_delivery_media.json', summary)
    progress = (ROOT / 'PROGRESS.md').read_text()
    progress = progress.replace('- 原生媒體逐項製作中；當前完成項以render_production_v5.json為準。',
        f"- 已從最終Master生成{len(summary['main_1080p_keys'])}張1080p主視角、{len(summary['preset_comparisons'])}張預設對比、{len(summary['videos'])}段動畫及{len(summary['native_8k_stills'])}張原生8K靜圖；每項實際規格見生產紀錄。")
    progress = progress.replace('- 最終網站源碼、完整ZIP及發布結果於封裝後記入外部發布資料。',
        '- 最終網站源碼與實際demo.html收入完整ZIP；完整ZIP雜湊與實際發布結果在封包後於包外記錄，避免自我遞迴。')
    (ROOT / 'PROGRESS.md').write_text(progress)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
