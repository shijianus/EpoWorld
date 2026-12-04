"""Write an offline remainder of an ordered V7 publication manifest.

Usage (all three JSON files are outside the complete package):
  python3 scripts/v7/remaining_publication.py \
    --manifest /path/site_uploads_v7.json \
    --receipts /path/actual_upload_receipts_v7.json \
    --output /path/remaining_uploads_v7.json

Receipts must be {"receipts": [{"uploaded": "releases/v7/…", "bytes": 123,
"sha256": "64 hexadecimal characters", "url": "https://host/releases/v7/…"}]}.
Only successful `uploaded` receipts are evidence; planned/reused log entries,
filenames alone and remembered remote state are not. This tool performs no
network requests and changes only the requested output JSON. Run it after the
complete package and publication manifest have been frozen. Pass its output to
the existing uploader as files_manifest; data.json still activates the release.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


PACKAGE = Path(__file__).resolve().parents[2]
STAGES = ('artifacts', 'aliases', 'runtime', 'release', 'activate')


def fixed_v7_key(key):
    return (isinstance(key, str) and key.startswith('releases/v7/')
            and all(part not in ('', '.', '..') for part in key.split('/'))
            and not any(character in key for character in ('?', '#', '\\')))


def stage(key):
    if key == 'data.json':
        return 'activate'
    if key == 'releases/catalog.json' or key.endswith('/release.json'):
        return 'release'
    if key.endswith('/runtime_manifest.json'):
        return 'runtime'
    return 'artifacts' if key.startswith('releases/v') else 'aliases'


def file_identity(path):
    """Hash the actual local bytes; never trust manifest size/hash metadata."""
    digest = hashlib.sha256()
    size = 0
    before = path.stat()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            size += len(block)
            digest.update(block)
    after = path.stat()
    if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            or size != after.st_size):
        raise ValueError('Local asset changed while reading: ' + str(path))
    return size, digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--receipts', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    manifest_path, receipts_path, output = (
        path.resolve() for path in (args.manifest, args.receipts, args.output))
    if output in (manifest_path, receipts_path) or output.is_relative_to(PACKAGE):
        raise ValueError('Output must be outside the package and must not replace either input.')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    receipt_document = json.loads(receipts_path.read_text(encoding='utf-8'))
    if not isinstance(manifest, dict) or str(manifest.get('release_version', '')).upper() != 'V7':
        raise ValueError('A complete V7 publication manifest is required.')
    files = manifest.get('files')
    receipts = receipt_document.get('receipts') if isinstance(receipt_document, dict) else None
    if not isinstance(files, list) or not isinstance(receipts, list):
        raise ValueError('Inputs require files and receipts arrays, respectively.')
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get('key'), str) or not isinstance(item.get('path'), str):
            raise ValueError('Every manifest item requires string key and absolute local path.')
        if not Path(item['path']).is_absolute():
            raise ValueError('Manifest paths must be absolute, as emitted by sync_release_metadata.py.')
    activations = [index for index, item in enumerate(files) if item['key'] == 'data.json']
    if activations and activations != [len(files) - 1]:
        raise ValueError('Input data.json must occur once, last; this tool never reorders publication.')

    by_key = defaultdict(list)
    ignored = []
    for index, receipt in enumerate(receipts):
        key = receipt.get('uploaded') if isinstance(receipt, dict) else None
        reason = None
        if not fixed_v7_key(key):
            reason = 'Not a successful uploaded receipt for an exact releases/v7/ fixed key.'
        elif (type(receipt.get('bytes')) is not int or receipt['bytes'] < 0
              or not isinstance(receipt.get('sha256'), str)
              or not re.fullmatch(r'[0-9a-fA-F]{64}', receipt['sha256'])):
            reason = 'Receipt lacks an exact byte count or valid SHA-256.'
        else:
            try:
                url = urlsplit(receipt.get('url', ''))
                if (url.scheme not in ('https', 'http') or not url.netloc
                        or url.username or url.password or url.query or url.fragment
                        or url.path != '/' + key):
                    reason = 'Receipt URL does not identify the exact uploaded fixed key.'
            except (TypeError, ValueError):
                reason = 'Receipt URL is invalid.'
        if reason:
            ignored.append({'receipt_index': index, 'uploaded': key, 'reason': reason})
        else:
            by_key[key].append((index, receipt))

    remaining, already_uploaded, unmatched = [], [], []
    for item in files:  # Stable filter: catalog, aliases and activation retain their positions.
        key = item['key']
        candidates = by_key.get(key, []) if fixed_v7_key(key) else []
        if not candidates:
            remaining.append(item)
            continue
        identities = {(row['bytes'], row['sha256'].lower(), urlsplit(row['url']).netloc)
                      for _, row in candidates}
        if len(identities) != 1:
            remaining.append(item)
            unmatched.append({'key': key, 'reason': 'Conflicting receipts; item retained.'})
            continue
        size, digest = file_identity(Path(item['path']))
        receipt_index, receipt = candidates[0]
        if size != receipt['bytes'] or digest != receipt['sha256'].lower():
            remaining.append(item)
            unmatched.append({'key': key, 'reason': 'Actual local bytes/SHA-256 differ from receipt; item retained.'})
            continue
        already_uploaded.append({'key': key, 'path': item['path'], 'bytes': size,
                                 'sha256': digest, 'url': receipt['url'],
                                 'receipt_index': receipt_index})

    result = dict(manifest)
    counts = Counter(stage(item['key']) for item in remaining)
    result.update(files=remaining, file_count=len(remaining),
                  total_bytes=sum(Path(item['path']).stat().st_size for item in remaining),
                  publication_stages=[{'stage': name, 'files': counts[name]} for name in STAGES],
                  source_manifest=str(manifest_path), source_receipts=str(receipts_path),
                  remaining_created_utc=datetime.now(timezone.utc).isoformat(),
                  original_file_count=len(files), already_uploaded=already_uploaded,
                  already_uploaded_count=len(already_uploaded),
                  already_uploaded_bytes=sum(item['bytes'] for item in already_uploaded),
                  ignored_receipts=ignored, unmatched_receipts=unmatched,
                  original_order_preserved=True,
                  data_json_activation_last=not activations or remaining[-1]['key'] == 'data.json',
                  omission_policy='Exact releases/v7/ key + successful uploaded receipt URL + actual local byte count and SHA-256. No remote requests; aliases, catalog and data.json are never omitted.')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'output': str(output), 'remaining_files': len(remaining),
                      'already_uploaded_count': len(already_uploaded),
                      'already_uploaded_bytes': result['already_uploaded_bytes'],
                      'data_json_activation_last': result['data_json_activation_last']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
