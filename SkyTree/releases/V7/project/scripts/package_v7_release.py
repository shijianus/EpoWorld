"""Hash and package the completed V7 native model, runtime and whole website.

Run first without --zip to create inventory for site_source bundling, then:
  python3 scripts/package_v7_release.py --zip /absolute/SkyTree_Blender_Complete.zip
The two top-level hash manifests do not hash themselves or each other.
The complete ZIP hash is written outside the ZIP after it is closed.
"""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for chunk in iter(lambda:stream.read(8*1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def distributable(path):
 rel=path.relative_to(ROOT)
 return (path.is_file() and '__pycache__' not in rel.parts
  and not any(p.startswith(('_frames','_tiles')) for p in rel.parts)
  and not any(p in ('.git','.sites-state','node_modules') for p in rel.parts)
  and path.suffix not in ('.pyc','.blend1','.blend2','.tmp','.log','.lock'))
def entry(path):return {'path':path.relative_to(ROOT).as_posix(),'size_bytes':path.stat().st_size,'sha256':sha(path)}
def write(name,value):(ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--zip',type=Path)
args=parser.parse_args()
native=json.loads((ROOT/'native_scene_v7.json').read_text())
media_path=ROOT/'render_production_v7.json'
media=json.loads(media_path.read_text()) if media_path.exists() else {'items':[]}
master_sha=sha(ROOT/'SkyTree_Master.blend')
completed_media=[row for row in media.get('items',[])
 if row.get('status')=='reported_complete' and row.get('actual_blender_render')
 and row.get('source_sha256')==master_sha]
runtime=json.loads((ROOT/'reports/v7/runtime_asset_report.json').read_text())
inventory={'version':'V7','release_version':'V7','blender_version':native['blender_version'],
 'release_date':'2026-12-01','timezone':'America/Los_Angeles','source_animation_fps':native['fps'],
 'saved_render_engine':native['render_engine'],'source_blend':'SkyTree_Master.blend',
 'native_scene_report':'native_scene_v7.json','export_report':'export_stats_v7.json',
 'geometry_repair_report':'spatial_repairs_v7.json','runtime_asset_report':'reports/v7/runtime_asset_report.json',
 'runtime_manifest':'runtime/runtime_manifest.json','files':{},'media':completed_media,
 'source_blend_sha256':master_sha,
 'geometry_views':[],'key_images':[],'detail_images':[],'preset_images':[],'videos':[],
 'website_source':{'path':'site_source','contains_demo_html':(ROOT/'site_source/demo.html').is_file(),
                   'source_manifest':'site_source/source_manifest.json'},
 'quality_profiles':{name:row['whole_model'] for name,row in runtime['qualities'].items()},
 'limits':['Actual asset counts are not device FPS measurements.','Offline single HTML embeds mobile only; all tiers are in the complete local website.','The Blender native scene retains the complete environment system; Web adds a simplified whole-crown golden state.']}
for raw in completed_media:
 if raw.get('status')!='reported_complete' or not raw.get('actual_blender_render'):continue
 item={**raw,'path':raw['file'],'release_version':'V7'}
 kind=item.get('kind')
 category={'structure':'geometry_views','key':'key_images','preset':'preset_images','animation':'videos','8k_structure':'detail_images'}.get(kind,'detail_images')
 if raw.get('downscaled_thumbnail'):item['is_thumbnail']=True
 inventory[category].append(item)
for rel in ['SkyTree_Master.blend','SkyTree_Local_Viewer.html','README.md','CHANGELOG.md','release_notes_v7.json',
            'exports/SkyTree_Base.glb','exports/SkyTree_Mobile.glb','exports/SkyTree_Standard.glb',
            'exports/SkyTree_High.glb','exports/SkyTree_Ultra.glb']:
 path=ROOT/rel
 if path.exists():inventory['files'][rel]=entry(path)
write('delivery_inventory.json',inventory)
files=sorted((p for p in ROOT.rglob('*') if distributable(p)),key=lambda p:p.relative_to(ROOT).as_posix())
hash_files=[p for p in files if not(p.parent==ROOT and p.name in ('file_manifest.json','SHA256SUMS.txt'))]
rows=[entry(p) for p in hash_files]
write('file_manifest.json',{'schema_version':7,'release':'V7','file_count_excluding_hash_manifests':len(rows),
 'size_bytes_excluding_hash_manifests':sum(x['size_bytes'] for x in rows),
 'self_hash_exclusion':['file_manifest.json','SHA256SUMS.txt'],
 'note':'兩個頂層清單不計算自身或彼此的哈希；完整ZIP的最終SHA-256另外放在ZIP外。歷史清單保留原樣。',
 'files':rows})
(ROOT/'SHA256SUMS.txt').write_text('# V7; the two top-level hash manifests are intentionally excluded\n'+''.join(row['sha256']+'  '+row['path']+'\n' for row in rows))
if args.zip:
 args.zip.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(args.zip,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as archive:
  for path in sorted(ROOT.rglob('*')):
   if distributable(path):archive.write(path,path.relative_to(ROOT).as_posix())
 result={'release':'V7','release_version':'V7','filename':args.zip.name,'size_bytes':args.zip.stat().st_size,
  'sha256':sha(args.zip),'file_count':len(rows)+2,'files_in_zip':len(rows)+2,
  'path':str(args.zip.resolve()),'absolute_path':str(args.zip.resolve())}
 args.zip.with_suffix('.zip.sha256').write_text(result['sha256']+'  '+args.zip.name+'\n')
 (args.zip.parent/'zip_release_v7.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(result,ensure_ascii=False),flush=True)
else:print(json.dumps({'release':'V7','files_hashed':len(rows),'actual_media_items':len(completed_media),'website_source':inventory['website_source']},ensure_ascii=False),flush=True)
