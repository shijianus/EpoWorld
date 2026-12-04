"""Recover editable viewer source from an existing self-contained SkyTree HTML.

This copies the real viewer's implementation, replacing only its embedded model
and its load bootstrap for the small fallback page. It never substitutes a model.
Run once after recovering an improved standalone viewer:
    python scripts/recover_optimized_viewer_source.py
Do not run it against the inherited V1 viewer/index.html.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = re.compile(
    r'<script\b(?=[^>]*\bid=["\']skytree-embedded-glb["\'])[^>]*>'
    r'[\s\S]*?</script>', re.IGNORECASE,
)
EMBEDDED_LOADER = """const embedded=document.getElementById('skytree-embedded-glb');
const raw=atob(embedded.textContent.trim());
const bytes=new Uint8Array(raw.length);
for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
loadBuffer(bytes.buffer,'SkyTree_Base.glb · 已内嵌离线模型').catch(fail);"""
HTTP_LOADER = """if(location.protocol==='file:'){
fail(Error('备用页面请手动选择本地 GLB；单文件 SkyTree_Local_Viewer.html 可直接打开。'));
}else{
const src=new URLSearchParams(location.search).get('model')||'../exports/SkyTree_Base.glb';
fetch(src).then(r=>{if(!r.ok)throw Error('基础 GLB 尚未载入。');return r.arrayBuffer();})
.then(b=>loadBuffer(b,'SkyTree_Base.glb')).catch(fail);
}"""
TEMPLATE_BLOCK = """<script id="skytree-embedded-glb" type="application/octet-stream" data-filename="SkyTree_Base.glb" data-size="__SKYTREE_GLB_SIZE__" data-sha256="__SKYTREE_GLB_SHA256__">
__SKYTREE_GLB_BASE64__
</script>"""


def recover(source: Path, directory: Path) -> dict:
    source_bytes = source.read_bytes()
    html = source_bytes.decode('utf-8')
    match = PAYLOAD.search(html)
    if not match or EMBEDDED_LOADER not in html:
        raise ValueError('Expected the optimized self-contained SkyTree viewer with its model bootstrap.')
    opening = match.group(0).split('>', 1)[0]
    metadata = dict(re.findall(r'\b(data-[\w-]+)="([^"]*)"', opening))
    template = html[:match.start()] + TEMPLATE_BLOCK + html[match.end():]
    fallback = (html[:match.start()] + html[match.end():]).replace(EMBEDDED_LOADER, HTTP_LOADER, 1)
    directory.mkdir(parents=True, exist_ok=True)
    template_path = directory / 'viewer_template.html'
    fallback_path = directory / 'index.html'
    template_path.write_text(template, encoding='utf-8')
    fallback_path.write_text(fallback, encoding='utf-8')
    report = {
        'operation': 'Recover optimized V2 viewer implementation for subsequent V3 model embedding',
        'source_html': source.name,
        'source_html_sha256': hashlib.sha256(source_bytes).hexdigest(),
        'source_model_metadata': metadata,
        'source_model_is_v3': False,
        'template': 'viewer/viewer_template.html',
        'template_sha256': hashlib.sha256(template.encode('utf-8')).hexdigest(),
        'fallback': 'viewer/index.html',
        'preserved_features': [
            'WebGL 2 GLB renderer and actual source materials',
            'Shared-geometry instancing and material batches',
            'Measured FPS and per-frame draw-call HUD',
            '1x / 1.5x / 2x canvas pixel-ratio controls',
            'Main-tree, entrance and garden viewpoints',
            'Local GLB file picker, drag-and-drop and context recovery',
        ],
        'scope': 'Source recovery only; the existing offline HTML and embedded model are not modified.',
    }
    (directory / 'recovery_manifest.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'SkyTree_Local_Viewer.html')
    parser.add_argument('--directory', type=Path, default=ROOT / 'viewer')
    args = parser.parse_args()
    report = recover(args.source, args.directory)
    print(json.dumps({key: report[key] for key in ('template', 'fallback', 'source_html_sha256')}, ensure_ascii=False))
