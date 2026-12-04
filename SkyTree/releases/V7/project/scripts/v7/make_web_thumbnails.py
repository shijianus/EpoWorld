"""Create small web derivatives of completed actual V7 Blender still renders.

Run from the package root, AFTER the complete media queue finishes:
    python3 scripts/v7/make_web_thumbnails.py

Dependencies: Python 3.10+ and Pillow 9.1+ with WebP encoding support.
This is ordinary image resizing/encoding. No AI, Blender, network, render or
acceptance pass is involved. Original images are never modified. The script
only creates previews_v7/web/ files and atomically updates the supplied report.
It does not append derivatives to report.items or increase Blender-render counts.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import os

from PIL import Image


PACKAGE = Path(__file__).resolve().parents[2]
GENERATOR = 'skytree.web_thumbnails.v7'
STILL_SUFFIXES = {'.png', '.jpg', '.jpeg', '.tif', '.tiff', '.bmp', '.webp'}
THUMBNAIL_KINDS = {'thumbnail', 'preview_thumbnail', 'downscaled_thumbnail', 'web_thumbnail'}
COMPLETE_STATUSES = {'complete', 'completed', 'reported_complete', 'rendered'}


def sha256(path: Path) -> str:
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def resolve_source(package: Path, raw: str) -> Path:
    """Accept the production report's full package path or a preview basename."""
    relative = Path(raw)
    if relative.is_absolute():
        source = relative.resolve()
    elif relative.parts and relative.parts[0] == 'previews_v7':
        source = (package / relative).resolve()
    else:
        source = (package / 'previews_v7' / relative).resolve()
    # The script cannot read arbitrary report paths or write outside this
    # release's preview tree, including via a symlink.
    source.relative_to((package / 'previews_v7').resolve())
    return source


def make_derivative(source: Path, target: Path, package: Path,
                    max_width: int, quality: int) -> dict:
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + '.tmp')
    try:
        with Image.open(source) as original:
            if getattr(original, 'n_frames', 1) != 1:
                raise ValueError('A completed still item points to an animated image: ' + str(source))
            original.load()
            source_width, source_height = original.size
            original_mode = original.mode
            width = min(source_width, max_width)
            height = max(1, round(source_height * width / source_width))
            has_alpha = 'A' in original.getbands() or 'transparency' in original.info
            output_mode = 'RGBA' if has_alpha else 'RGB'
            image = original.convert(output_mode)
            operations = []
            if original_mode != output_mode:
                operations.append('colour-mode conversion required by WebP encoding')
            if image.size != (width, height):
                image = image.resize((width, height), Image.Resampling.LANCZOS)
                operations.append('aspect-preserving downscale with Lanczos')
            options = {'format': 'WEBP', 'quality': quality, 'method': 5}
            # Carry a supplied colour profile without changing the render's
            # colour treatment. No retouching, denoising or grading is added.
            if original.info.get('icc_profile'):
                options['icc_profile'] = original.info['icc_profile']
            image.save(temporary, **options)
            operations.append('lossy WebP encoding')
        os.replace(temporary, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return {
        'generator': GENERATOR,
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'source_path': source.relative_to(package).as_posix(),
        'source_actual_blender_render': True,
        'source_width': source_width,
        'source_height': source_height,
        'source_bytes': source.stat().st_size,
        'source_sha256': sha256(source),
        'path': target.relative_to(package).as_posix(),
        'width': width,
        'height': height,
        'bytes': target.stat().st_size,
        'sha256': sha256(target),
        'format': 'WebP',
        'quality': quality,
        'lossy': True,
        'maximum_width': max_width,
        'upscaled': False,
        'source_unchanged': True,
        'is_thumbnail': True,
        'actual_blender_render': False,
        'ai_generated': False,
        'operations': operations,
        'note': 'Display derivative of the actual source render; resizing/encoding only. The original image remains the full-resolution download.',
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=PACKAGE)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--max-width', type=int, default=1280)
    parser.add_argument('--quality', type=int, default=85)
    parser.add_argument('--expected-source-sha256', help='Only derive completed renders made from this final Master; default is the actual current Master hash.')
    args = parser.parse_args()
    if not 1 <= args.max_width <= 1280:
        parser.error('--max-width must be between 1 and 1280; the originals remain unchanged.')
    if not 1 <= args.quality <= 100:
        parser.error('--quality must be between 1 and 100.')
    package = args.package.resolve()
    report_path = args.report.resolve() if args.report else package / 'render_production_v7.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    if not isinstance(report, dict) or not isinstance(report.get('items'), list):
        raise ValueError('The production report must be an object containing its completed items array.')
    preview_root = (package / 'previews_v7').resolve()
    web_root = (preview_root / 'web').resolve()
    web_root.relative_to(preview_root)
    processed, output_sources = {}, {}
    skipped = Counter()
    skipped_files = []
    expected_source=args.expected_source_sha256 or sha256(package/'SkyTree_Master.blend')

    for item in report['items']:
        if not isinstance(item, dict):
            skipped['non_item'] += 1
            continue
        if item.get('is_thumbnail') or item.get('downscaled_thumbnail') or item.get('kind') in THUMBNAIL_KINDS:
            skipped['existing_derivative'] += 1
            continue
        if item.get('actual_blender_render') is not True:
            skipped['not_actual_blender_render'] += 1
            continue
        if item.get('source_sha256')!=expected_source:
            skipped['different_native_checkpoint'] += 1
            continue
        if item.get('status') and item['status'] not in COMPLETE_STATUSES:
            skipped['not_completed'] += 1
            continue
        raw = item.get('path') or item.get('file')
        if not raw or item.get('media_type') == 'video' or Path(raw).suffix.lower() not in STILL_SUFFIXES:
            skipped['video_or_non_still'] += 1
            continue
        source = resolve_source(package, str(raw))
        relative = source.relative_to(preview_root)
        if relative.parts[0] == 'web':
            skipped['web_derivative'] += 1
            continue
        if not source.is_file():
            skipped['source_missing'] += 1
            skipped_files.append({'file': str(raw), 'reason': 'source image missing; no thumbnail claimed'})
            continue
        if source not in processed:
            target = (web_root / relative.with_suffix('.webp')).resolve()
            target.relative_to(web_root)
            if target in output_sources and output_sources[target] != source:
                # Preserve both independently named source formats if they
                # share a stem; never silently overwrite another derivative.
                target = target.with_name(relative.name + '.webp')
            output_sources[target] = source
            derivative = make_derivative(source, target, package, args.max_width, args.quality)
            processed[source] = derivative
            print(json.dumps({'thumbnail': derivative['path'], 'source': derivative['source_path'],
                              'width': derivative['width'], 'height': derivative['height'],
                              'bytes': derivative['bytes']}, ensure_ascii=False), flush=True)
        derivative = processed[source]
        item['thumbnail_path'] = derivative['path']
        item['thumbnail_width'] = derivative['width']
        item['thumbnail_height'] = derivative['height']
        item['thumbnail_bytes'] = derivative['bytes']
        item['thumbnail_sha256'] = derivative['sha256']
        item['thumbnail_format'] = 'WebP'
        item['thumbnail_is_derived'] = True

    # Keep unrelated derivative records. Re-running this producer replaces its
    # own rows, without adding a synthetic rendering to the original items.
    previous = report.get('web_image_derivatives', [])
    if not isinstance(previous, list):
        raise ValueError('web_image_derivatives already exists but is not an array; preserve it before changing its schema.')
    retained = [row for row in previous if not isinstance(row, dict) or row.get('generator') != GENERATOR]
    report['web_image_derivatives'] = retained + list(processed.values())
    report['web_image_derivatives_updated_utc'] = datetime.now(timezone.utc).isoformat()
    report['web_image_derivative_policy'] = {
        'generator': GENERATOR,
        'maximum_width': args.max_width,
        'quality': args.quality,
        'format': 'WebP',
        'original_images_modified': False,
        'new_blender_render_items': 0,
        'ai_used': False,
        'required_native_source_sha256': expected_source,
        'derived_images': len(processed),
        'skipped_counts': dict(skipped),
        'skipped_missing_sources': skipped_files,
        'inventory_order': 'Regenerate delivery_inventory after this step so original image rows retain thumbnail_path.',
    }
    temporary_report = report_path.with_name(report_path.name + '.tmp')
    temporary_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary_report, report_path)
    print(json.dumps({'report': str(report_path), 'web_derivatives': len(processed),
                      'original_render_items': len(report['items']), 'new_blender_renders': 0,
                      'skipped': dict(skipped)}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
