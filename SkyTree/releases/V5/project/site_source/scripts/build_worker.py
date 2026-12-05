"""Assemble the dependency-free Worker from editable source; no publication."""
from pathlib import Path
import argparse
import json
import shutil


def build(base: Path):
    source = (base/'worker/index.template.js').read_text(encoding='utf-8')
    source = source.replace('__SITE_HTML__',json.dumps((base/'index.html').read_text(encoding='utf-8'),ensure_ascii=False))
    source = source.replace('__VIEWER_HTML__',json.dumps((base/'viewer.html').read_text(encoding='utf-8'),ensure_ascii=False))
    (base/'worker/index.js').write_text(source,encoding='utf-8')
    (base/'dist/server').mkdir(parents=True,exist_ok=True)
    (base/'dist/.openai').mkdir(parents=True,exist_ok=True)
    (base/'dist/server/index.js').write_text(source,encoding='utf-8')
    shutil.copyfile(base/'.openai/hosting.json',base/'dist/.openai/hosting.json')
    return {'worker':str(base/'dist/server/index.js'),'network_dependencies':[]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps(build(args.source.resolve()),ensure_ascii=False))
