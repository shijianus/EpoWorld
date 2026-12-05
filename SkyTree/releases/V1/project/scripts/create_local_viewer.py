"""Embed the actual delivered GLB into one self-contained offline HTML viewer.

Run with standard Python, no Blender required:
    python scripts/create_local_viewer.py
The input defaults to this package's viewer/index.html and exports/SkyTree_Base.glb.
The resulting SkyTree_Local_Viewer.html requires no server, fetch, CDN or network.
The viewer source owns the fixed main-tree focus: glTF target (0, 13, 0),
distance 78 m, yaw 0 toward the entrance side. This builder preserves that
view and never fits the full distant-terrain bounding box.
"""
from pathlib import Path
import argparse
import base64
import hashlib

ROOT = Path(__file__).resolve().parents[1]

def create_viewer(viewer_path: Path, glb_path: Path, output_path: Path) -> None:
    html = viewer_path.read_text(encoding='utf-8')
    glb = glb_path.read_bytes()
    encoded = base64.b64encode(glb).decode('ascii')
    sha256 = hashlib.sha256(glb).hexdigest()
    # Base64 contains no '<', quotes or backslashes, so it cannot terminate this
    # inert script element or introduce executable source. Only the real GLB
    # bytes are embedded. The existing viewer's GLB parser handles the payload.
    payload = (
        '<script id="skytree-embedded-glb" type="application/octet-stream" '
        f'data-filename="SkyTree_Base.glb" data-size="{len(glb)}" '
        f'data-sha256="{sha256}">\n{encoded}\n</script>\n'
    )
    html = html.replace('<title>天空树 · 本地模型查看器</title>',
                        '<title>天空树 · 单文件离线模型查看器</title>', 1)
    html = html.replace('<p>拖动旋转 · 滚轮缩放 · Shift 拖动平移</p>', '<p>拖动旋转 · 滚轮缩放 · Shift 拖动平移</p><p>完整天空、天气与四季功能请使用 .blend 工程</p>', 1)
    html = html.replace('<script>\n\'use strict\';', payload + '<script>\n\'use strict\';', 1)
    old = "if(location.protocol!=='file:'){const src=new URLSearchParams(location.search).get('model')||'/exports/SkyTree_Base.glb';fetch(src).then(r=>{if(!r.ok)throw Error('在线模型尚未载入。');return r.arrayBuffer()}).then(b=>loadBuffer(b,'SkyTree_Base.glb')).catch(fail)}else fail(Error(''));"
    new = """const embedded=document.getElementById('skytree-embedded-glb');
const raw=atob(embedded.textContent.trim());
const bytes=new Uint8Array(raw.length);
for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
loadBuffer(bytes.buffer,'SkyTree_Base.glb · 已内嵌离线模型').catch(fail);"""
    if old not in html:
        raise RuntimeError('Source viewer bootstrap has changed; update the exact offline insertion point.')
    html = html.replace(old, new, 1)
    html = html.replace('模型首次加载可能需要一些时间。<br>本地使用时，请选择已解压的 SkyTree_Base.glb。',
                        '正在读取本文件内嵌的真实 GLB 模型。<br>完整天空、天气和季节功能请使用 Blender 工程。', 1)
    html = html.replace('基础 GLB 查看器 · 天空、天气与季节功能请使用 Blender 工程',
                        '单文件离线 GLB 查看器 · 完整天空、天气与季节功能请使用 Blender 工程', 1)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding='utf-8')
    print(f'Created: {output_path}')
    print(f'Embedded actual GLB: {glb_path.name} ({len(glb):,} bytes)')
    print(f'GLB SHA-256: {sha256}')
    print(f'HTML size: {output_path.stat().st_size:,} bytes')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--viewer', type=Path, default=ROOT / 'viewer' / 'index.html')
    parser.add_argument('--glb', type=Path, default=ROOT / 'exports' / 'SkyTree_Base.glb')
    parser.add_argument('--output', type=Path, default=ROOT / 'SkyTree_Local_Viewer.html')
    args = parser.parse_args()
    create_viewer(args.viewer, args.glb, args.output)
