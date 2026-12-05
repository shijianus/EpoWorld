"""Create the single complete ZIP and required size/hash manifests.
Run with ordinary Python: python3 scripts/package_release.py
This is packaging, not an acceptance test. The two manifest files do not hash
one another or themselves; the complete ZIP has an external SHA-256 sidecar.
"""
from pathlib import Path
import hashlib,json,zipfile,time
ROOT=Path(__file__).resolve().parents[1]
EXCLUDE={'SHA256SUMS.txt','file_manifest.json'}
def included(p):
 rel=p.relative_to(ROOT)
 return p.is_file() and not any(x in ('__pycache__','frame_sequences') for x in rel.parts) and not p.name.endswith(('.blend1','.blend2','.pyc')) and p.name!='00_Project_Start.blend'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
 return h.hexdigest()
files=sorted([p for p in ROOT.rglob('*') if included(p) and p.relative_to(ROOT).as_posix() not in EXCLUDE],key=lambda p:p.relative_to(ROOT).as_posix())
rows=[dict(path=p.relative_to(ROOT).as_posix(),size_bytes=p.stat().st_size,sha256=digest(p)) for p in files]
manifest={'project':'SkyTree Blender Complete','created_date':'2026-11-30','hash_algorithm':'SHA-256','manifest_hash_exclusions':['SHA256SUMS.txt','file_manifest.json'],'note':'两份清单不参与自身或相互哈希；其余交付文件逐个记录实际字节数与SHA-256。完整ZIP哈希在外部同名.sha256文件及下载页提供。','file_count_excluding_manifests':len(rows),'total_bytes_excluding_manifests':sum(r['size_bytes'] for r in rows),'files':rows}
(ROOT/'file_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(ROOT/'SHA256SUMS.txt').write_text('# Manifests do not hash themselves or each other. ZIP hash is outside the archive.\n'+''.join(r['sha256']+'  '+r['path']+'\n' for r in rows),encoding='utf8')
zip_path=ROOT.parent/'SkyTree_Blender_Complete.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
 for p in sorted([p for p in ROOT.rglob('*') if included(p)],key=lambda p:p.relative_to(ROOT).as_posix()):z.write(p,p.relative_to(ROOT).as_posix())
sha=digest(zip_path);size=zip_path.stat().st_size
(zip_path.parent/(zip_path.name+'.sha256')).write_text(sha+'  '+zip_path.name+'\n')
meta={'filename':zip_path.name,'absolute_path':str(zip_path),'size_bytes':size,'sha256':sha,'files_in_zip':len(rows)+2,'blender':'4.3.2','default_state':'Film_Base'}
(zip_path.parent/'release_metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(meta,ensure_ascii=False),flush=True)
