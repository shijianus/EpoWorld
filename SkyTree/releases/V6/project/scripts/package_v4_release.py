"""Produce V4 inventories, hashes and the complete single ZIP.

Run after final Master, GLB, viewer, previews and site_source are all present:
  python3 scripts/package_v4_release.py --zip /absolute/SkyTree_Blender_Complete.zip
Hashes list all distributable files except the two self-referencing hash files.
No Blender generation, environment inspection or reimport is performed here.
"""
import argparse,hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def good(path):
 rel=path.relative_to(ROOT)
 return path.is_file() and '__pycache__' not in rel.parts and not any(x.startswith('_frames_') for x in rel.parts) and path.suffix not in ('.pyc','.blend1','.blend2','.tmp','.log') and not any(x in ('.git','.sites-state','node_modules') for x in rel.parts)
def entry(path):return {'path':path.relative_to(ROOT).as_posix(),'size_bytes':path.stat().st_size,'sha256':sha(path)}
parser=argparse.ArgumentParser();parser.add_argument('--zip',type=Path);args=parser.parse_args()
media=json.loads((ROOT/'render_production_v4.json').read_text()) if (ROOT/'render_production_v4.json').exists() else {'items':[]}
inventory={'version':'V4','release_version':'V4','blender_version':'4.3.2','source_animation_fps':60,'saved_render_engine':'BLENDER_EEVEE_NEXT','release_date':'2026-11-30','timezone':'America/Los_Angeles','source_blend':'SkyTree_Master.blend','files':{},'media':media['items'],'website_source':{'path':'site_source','contains_demo_html':(ROOT/'site_source/demo.html').is_file(),'source_manifest':'site_source/source_manifest.json'},'limits':['8K output and 60fps timeline do not establish real-time 8K60 performance.','Native Blender functionality is broader than GLB and the browser viewer.']}
for key in ['geometry_views','key_images','detail_images','preset_images','videos']:
 inventory[key]=[]
for raw in media['items']:
 item=dict(raw);item.update({'path':raw['file'],'release_version':'V4','status':'reported_complete'})
 category={'structure':'geometry_views','key':'key_images','preset':'preset_images','animation':'videos','8k_structure':'detail_images'}.get(item.get('kind'),'detail_images')
 inventory[category].append(item)
for rel in ['SkyTree_Master.blend','exports/SkyTree_Base.glb','SkyTree_Local_Viewer.html','README.md','CHANGELOG.md','release_notes_v4.json']:
 inventory['files'][rel]=entry(ROOT/rel)
(ROOT/'delivery_inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n')
files=sorted((p for p in ROOT.rglob('*') if good(p)),key=lambda p:p.relative_to(ROOT).as_posix())
hashfiles=[p for p in files if p.name not in ('file_manifest.json','SHA256SUMS.txt') or p.parent!=ROOT]
entries=[entry(p) for p in hashfiles]
manifest={'schema_version':4,'release':'V4','file_count_excluding_hash_manifests':len(entries),'size_bytes_excluding_hash_manifests':sum(x['size_bytes'] for x in entries),'self_hash_exclusion':['file_manifest.json','SHA256SUMS.txt'],'note':'清单文件不参与自身或彼此的哈希；完整 ZIP 的 SHA-256 单独写入 ZIP 外的同名 .sha256 文件。','files':entries}
(ROOT/'file_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(ROOT/'SHA256SUMS.txt').write_text('# V4; file_manifest.json and SHA256SUMS.txt intentionally excluded\n'+''.join(x['sha256']+'  '+x['path']+'\n' for x in entries))
if args.zip:
 args.zip.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(args.zip,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
  for p in sorted(ROOT.rglob('*')):
   if good(p):z.write(p,p.relative_to(ROOT).as_posix())
 result={'release':'V4','release_version':'V4','filename':args.zip.name,'size_bytes':args.zip.stat().st_size,'sha256':sha(args.zip),'file_count':len(entries)+2,'files_in_zip':len(entries)+2,'path':str(args.zip),'absolute_path':str(args.zip.resolve())}
 args.zip.with_suffix('.zip.sha256').write_text(result['sha256']+'  '+args.zip.name+'\n')
 (args.zip.parent/'zip_release_v4.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(result,ensure_ascii=False),flush=True)
else:print(json.dumps({'release':'V4','files_hashed':len(entries),'website_source':inventory['website_source']},ensure_ascii=False),flush=True)
