"""Build the actual V7 mobile offline explorer; no Blender or network is used.

python scripts/create_local_viewer.py

Only the four actual mobile-zone GLBs are embedded. Their base64 blocks are
inert HTML data and are decoded one zone at a time when requested. Desktop
quality buttons remain unavailable in this standalone file; the complete local
website supplies mobile/standard/high/ultra from package/runtime.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
IN_SOURCE_BUNDLE = (ROOT/'source_bundle.json').is_file()
PACKAGE_ROOT = ROOT.parent if IN_SOURCE_BUNDLE else ROOT
VIEWER_ROOT = ROOT/'viewer_source' if IN_SOURCE_BUNDLE else ROOT/'viewer'
MARKER = '<!--SKYTREE_OFFLINE_PAYLOAD-->'
ZONES = ('core','interior','courtyard','distant')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def assemble_template(viewer_path: Path) -> str:
    source_root = viewer_path.parent
    source_files = [source_root/'viewer_shell.html', source_root/'runtime_v7.js', source_root/'geometry_v7.js']
    if viewer_path.name == 'viewer_template.html' and all(p.is_file() for p in source_files):
        shell, runtime, geometry = (p.read_text(encoding='utf-8') for p in source_files)
        template = shell.replace('/*SKYTREE_RUNTIME_SOURCE*/',runtime+'\n'+geometry)
        viewer_path.write_text(template, encoding='utf-8')
        (source_root/'index.html').write_text(template, encoding='utf-8')
    else:
        template = viewer_path.read_text(encoding='utf-8')
    if template.count(MARKER) != 1:
        raise ValueError('The V7 viewer template must contain exactly one inert offline-payload marker.')
    return template


def create_viewer(template_path: Path, manifest_path: Path, output_path: Path, metadata_path: Path) -> dict:
    package = manifest_path.resolve().parent.parent
    source_bytes = manifest_path.read_bytes()
    manifest = json.loads(source_bytes)
    if manifest.get('version') != 'V7' or manifest.get('up_axis') != 'Y' or manifest.get('units') != 'meters':
        raise ValueError('The actual V7 Y-up, meter-based runtime manifest is required.')
    mobile = manifest['qualities']['mobile']
    offline = dict(manifest)
    offline['qualities'] = {'mobile':mobile}
    offline['offline'] = {'embedded_quality':'mobile','available_qualities':['mobile'],
                          'decode_policy':'Only decode an actual embedded zone when requested.',
                          'other_qualities':'Use the complete local website for standard/high/ultra.'}
    safe_manifest = json.dumps(offline, ensure_ascii=False, separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    payload = ['<script id="skytree-manifest" type="application/json">'+safe_manifest+'</script>']
    rows = []
    for zone in ZONES:
        entry = mobile['zones'][zone]
        relative = urlsplit(entry['url']).path.lstrip('/')
        path = (package/relative).resolve()
        path.relative_to(package)
        if not relative.startswith('runtime/mobile/'):
            raise ValueError('Offline mobile zones must refer to package/runtime/mobile/.')
        binary = path.read_bytes()
        if len(binary) != entry['bytes']:
            raise ValueError('The runtime manifest byte count does not describe the actual '+zone+' GLB.')
        payload.append('<script id="skytree-zone-mobile-'+zone+'" type="application/octet-stream">'+base64.b64encode(binary).decode('ascii')+'</script>')
        rows.append({'zone':zone,'path':relative,'url':entry['url'],'size_bytes':len(binary),
                     'sha256':digest(binary),'triangles':entry.get('triangles')})
    template = assemble_template(template_path)
    html = template.replace(MARKER,'\n'.join(payload))
    encoded = html.encode('utf-8')
    output_path.parent.mkdir(parents=True,exist_ok=True)
    temporary = output_path.with_name(output_path.name+'.tmp')
    temporary.write_bytes(encoded)
    temporary.replace(output_path)
    report = {'release_version':'V7','created_utc':datetime.now(timezone.utc).isoformat(),
              'embedded_quality':'mobile','embedded_zones':rows,'embedded_zone_count':len(rows),
              'embedded_glb_bytes':sum(row['size_bytes'] for row in rows),
              'runtime_manifest_path':manifest_path.relative_to(package).as_posix(),
              'runtime_manifest_sha256':digest(source_bytes),'embedded_manifest_sha256':digest(safe_manifest.encode('utf-8')),
              'template':template_path.name,'template_sha256':digest(template.encode('utf-8')),
              'output':output_path.name,'html_size_bytes':len(encoded),'html_sha256':digest(encoded),
              'method':'Exact mobile GLB bytes in four inert base64 blocks; deferred per-zone decoding; shared exported navigation skeleton.',
              'external_dependencies':[],'higher_quality_embedded':False,
              'scope':'Mobile base geometry, V5 leaf shape/palette/source normals, selected material families, and a local golden main-crown toggle with analytical warm fill. Full qualities use the local website. Blender environment and editing remain in the native project.'}
    metadata_path.parent.mkdir(parents=True,exist_ok=True)
    metadata_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'output':str(output_path),'html_size_bytes':len(encoded),'html_sha256':report['html_sha256'],
                      'embedded_quality':'mobile','zones':len(rows),'embedded_glb_bytes':report['embedded_glb_bytes']},ensure_ascii=False),flush=True)
    return report


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template',type=Path,default=VIEWER_ROOT/'viewer_template.html')
    parser.add_argument('--manifest',type=Path,default=PACKAGE_ROOT/'runtime/runtime_manifest.json')
    parser.add_argument('--output',type=Path,default=ROOT/('demo.html' if IN_SOURCE_BUNDLE else 'SkyTree_Local_Viewer.html'))
    parser.add_argument('--metadata',type=Path,default=ROOT/'demo_model.json' if IN_SOURCE_BUNDLE else VIEWER_ROOT/'embedded_model.json')
    args=parser.parse_args()
    create_viewer(args.template,args.manifest,args.output,args.metadata)
