"""Embed the delivered GLB in the recovered optimized offline viewer.

Run after exporting the current model:
    python scripts/create_local_viewer.py

The template was recovered from the actual optimized V2 single-file viewer.
Its WebGL batching, instancing, FPS/draw-call HUD, resolution controls, camera
presets and local file picker remain editable in viewer/viewer_template.html.
No network, external JavaScript, generated substitute geometry or Blender is
used by this builder. It does not read or modify the .blend file.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ('__SKYTREE_GLB_SIZE__', '__SKYTREE_GLB_SHA256__', '__SKYTREE_GLB_BASE64__')


def create_viewer(viewer_path: Path, glb_path: Path, output_path: Path,
                  metadata_path: Path | None = None) -> dict:
    template = viewer_path.read_text(encoding='utf-8')
    if any(template.count(token) != 1 for token in TOKENS):
        raise ValueError('Use the recovered viewer/viewer_template.html; each embedding token must occur exactly once.')
    glb = glb_path.read_bytes()
    sha256 = hashlib.sha256(glb).hexdigest()
    # Base64 cannot contain '<', quotes or backslashes. It cannot terminate the
    # inert script element or inject executable source. Embed these exact bytes.
    html = (template.replace(TOKENS[0], str(len(glb)))
            .replace(TOKENS[1], sha256)
            .replace(TOKENS[2], base64.b64encode(glb).decode('ascii')))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_name(output_path.name + '.tmp')
    temporary.write_text(html, encoding='utf-8')
    temporary.replace(output_path)
    report = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'input_glb': glb_path.name,
        'glb_size_bytes': len(glb),
        'glb_sha256': sha256,
        'template': viewer_path.name,
        'template_sha256': hashlib.sha256(template.encode('utf-8')).hexdigest(),
        'output': output_path.name,
        'html_size_bytes': output_path.stat().st_size,
        'html_sha256': hashlib.sha256(html.encode('utf-8')).hexdigest(),
        'method': 'Exact GLB bytes embedded as base64; optimized recovered viewer source retained',
        'external_dependencies': [],
        'scope': 'Static base geometry and compatible materials. Complete environment and editable animation remain in .blend.',
    }
    if metadata_path:
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        metadata_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False), flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template', '--viewer', dest='template', type=Path, default=ROOT / 'viewer' / 'viewer_template.html')
    parser.add_argument('--glb', type=Path, default=ROOT / 'exports' / 'SkyTree_Base.glb')
    parser.add_argument('--output', type=Path, default=ROOT / 'SkyTree_Local_Viewer.html')
    parser.add_argument('--metadata', type=Path, default=ROOT / 'viewer' / 'embedded_model.json')
    args = parser.parse_args()
    create_viewer(args.template, args.glb, args.output, args.metadata)
