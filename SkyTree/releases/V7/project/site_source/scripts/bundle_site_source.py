"""Copy a complete reconstructable website into the model package BEFORE ZIP.

Final use (after current GLB, embedded viewer, and delivery_inventory exist):
    python scripts/bundle_site_source.py --package /absolute/package --version V7
--source-only prepares editable files while the model is still being produced;
it does not claim the demonstration HTML or current-model bundle is complete.

No Git state, credentials, upload token, npm/pip cache, or external libraries
are copied. The final demo.html is an exact copy of the actual offline viewer.
Local metadata omits the current ZIP's own hash. A later live metadata sync
must write only outside this package; modifying the package requires re-ZIP.
"""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from build_worker import build
from release_metadata import build_data,digest,normalize_version,read_json,write_json

SITE = Path(__file__).resolve().parents[1]
BASE_FILES = [
    'index.html','viewer.html','HOSTING.md','README_RECONSTRUCTION.md',
    'release_router.json',
    'worker/index.template.js',
    'scripts/build_worker.py','scripts/upload_release.py','scripts/release_metadata.py',
    'scripts/sync_release_metadata.py','scripts/rebuild_local_metadata.py',
    'scripts/serve_local.py','scripts/bundle_site_source.py',
    'releases/schema.json','releases/SCHEMA.md',
]
PUBLIC_HOSTING_KEYS = {'project_id','d1','r2','static','capabilities','plugins','connectors'}


def list_source_files(root:Path):
    return sorted((p for p in root.rglob('*') if p.is_file() and p.name!='source_manifest.json'),key=lambda p:p.relative_to(root).as_posix())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package',type=Path,required=True)
    parser.add_argument('--version',default='V7')
    parser.add_argument('--source-only',action='store_true')
    args=parser.parse_args()
    package=args.package.resolve();version=normalize_version(args.version);slug=version.lower()
    inventory=read_json(package/'delivery_inventory.json')
    if not args.source_only and str(inventory.get('release_version','')).upper()!=version:
        raise ValueError('Final source bundle requires the actual current-version package inventory.')
    demo_source=package/'SkyTree_Local_Viewer.html'
    embedded=read_json(package/'viewer'/'embedded_model.json')
    if not args.source_only:
        if not demo_source.is_file() or not embedded:
            raise FileNotFoundError('Refresh the actual single-file viewer before bundling the final demonstration HTML.')
        if embedded.get('html_sha256')!=digest(demo_source):
            raise ValueError('Offline HTML metadata must describe the actual HTML bytes.')
        if int(version[1:])>=5:
            if embedded.get('embedded_quality')!='mobile' or embedded.get('embedded_zone_count')!=4:
                raise ValueError('V5+ offline demo must contain the four actual mobile zones.')
            if embedded.get('runtime_manifest_sha256')!=digest(package/'runtime/runtime_manifest.json'):
                raise ValueError('Regenerate the offline viewer from the final runtime manifest before bundling.')
            for row in embedded['embedded_zones']:
                source=(package/row['path']).resolve();source.relative_to(package)
                if digest(source)!=row['sha256']:
                    raise ValueError('An embedded mobile zone changed after offline generation: '+row['path'])
        elif embedded.get('glb_sha256')!=digest(package/'exports/SkyTree_Base.glb'):
            raise ValueError('Offline HTML metadata must describe the actual base GLB.')
    routing=read_json(SITE/'release_router.json')
    required_files=BASE_FILES+[routing[key] for key in ('fallback_site_html','fallback_viewer_html') if routing.get(key)]
    missing=[relative for relative in required_files if not (SITE/relative).is_file()]
    if missing and not args.source_only:
        raise FileNotFoundError('Required website source files are not prepared: '+', '.join(missing))
    target=package/'site_source'
    with tempfile.TemporaryDirectory(prefix='skytree-site-source-',dir=package.parent) as temporary:
        stage=Path(temporary)/'site_source';stage.mkdir()
        copies=[relative for relative in required_files if (SITE/relative).is_file()]
        copies += [p.relative_to(SITE).as_posix() for folder in ('releases/notes','releases/history')
                   for p in sorted((SITE/folder).glob('*.json'))]
        for relative in copies:
            destination=stage/relative;destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(SITE/relative,destination)
        if int(version[1:])>=5:
            for name in ('runtime_'+slug+'.js','geometry_'+slug+'.js','viewer_shell.html','viewer_template.html','contract_'+slug+'.json'):
                source=package/'viewer'/name
                if source.is_file():
                    destination=stage/'viewer_source'/name;destination.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(source,destination)
                elif not args.source_only:
                    raise FileNotFoundError('Missing actual viewer source: '+name)
            shutil.copy2(package/'scripts/create_local_viewer.py',stage/'scripts/create_local_viewer.py')
        # Include only non-secret deployment configuration. Access credentials
        # are neither source dependencies nor acceptable package contents.
        hosting=read_json(SITE/'.openai/hosting.json')
        write_json(stage/'.openai/hosting.json',{key:value for key,value in hosting.items() if key in PUBLIC_HOSTING_KEYS})
        package_notes=package/f'release_notes_{slug}.json'
        if package_notes.is_file():
            shutil.copy2(package_notes,stage/'releases/notes'/f'{slug}.json')
        if not args.source_only:
            shutil.copy2(demo_source,stage/'demo.html')
            demo_record={
                'release_version':version,'source':'../SkyTree_Local_Viewer.html','method':'Exact byte-for-byte copy of the final self-contained viewer',
                'html_size_bytes':demo_source.stat().st_size,'html_sha256':embedded['html_sha256'],
                'external_dependencies':[],
            }
            if int(version[1:])>=5:
                demo_record.update(embedded_quality='mobile',embedded_zones=embedded['embedded_zones'],
                                   embedded_glb_bytes=embedded['embedded_glb_bytes'],
                                   runtime_manifest_sha256=embedded['runtime_manifest_sha256'])
            else:
                demo_record.update(glb_sha256=embedded['glb_sha256'],glb_size_bytes=embedded['glb_size_bytes'])
            write_json(stage/'demo_model.json',demo_record)
        write_json(stage/'source_bundle.json',{
            'release_version':version,'created_utc':datetime.now(timezone.utc).isoformat(),
            'status':'source_only_pending_model' if args.source_only else 'complete_sources_and_actual_demo',
            'source_base_release':'V'+str(int(version[1:])-1),
            'source_revision_note':'The editable release source is represented by its actual source_manifest hashes; no unobserved commit is claimed.',
            'entrypoints':{'website':'index.html','online_model':'viewer.html','offline_demo':'demo.html' if not args.source_only else None},
            'runtime':'Python 3.10+ standard library for local serving/building; WebGL 2 browser for models',
            'metadata_policy':'Bundled current-release metadata excludes current ZIP size/hash and self-referential manifest hashes. Final live metadata is generated outside the package after ZIP.',
            'package_asset_dependencies':['../exports/','../runtime/','../SkyTree_Master.blend','../previews_'+slug+'/',
                                          '../history/releases/v3/SkyTree_Blender_Complete.zip'],
            'external_history_note':'V4, V5 and V6 historical archives retain their published absolute URLs and require internet; current models, runtime zones, media and pages work offline.',
            'outer_archive_note':'The original current outer ZIP can be supplied to serve_local.py with --current-zip; it is never recursively embedded into itself.',
            'credentials_included':False,'git_metadata_included':False,'missing_source_files':missing,
        })
        build(stage)
        # Placeholder paths make the pre-metadata file count stable. The source
        # manifest itself is excluded from its own hash and count.
        write_json(stage/'data.json',{})
        write_json(stage/'releases/catalog.json',{})
        write_json(stage/'releases'/slug/'release.json',{})
        planned_count=len(list_source_files(stage))
        write_json(stage/'source_manifest.json',{'release_version':version,'file_count':planned_count,'status':'building'})
        # build_data normally checks package/site_source. For this staged build
        # supply its source-presence result explicitly after creating real demo.
        data=build_data(package,stage,version,mode='local')
        bundled=not args.source_only
        if str(inventory.get('release_version','')).upper()==version:
            for key,relative in (('demo','demo.html'),('source_manifest','source_manifest.json'),('source_readme','README_RECONSTRUCTION.md')):
                if key in data['files'] and (stage/relative).is_file():
                    data['files'][key].update(available=True,status='prepared',local_copy=True)
        data['source_bundle'].update(included=bundled,file_count=planned_count)
        current=data['release_catalog']['releases'][0]
        current.update(source_included=bundled,source_file_count=planned_count)
        if bundled:
            for issue in current.get('issues',[]):
                if issue.get('id')=='SITE-01':
                    if issue.get('status') not in ('fixed','resolved','implemented'):
                        issue['status']='implemented'
                    if not issue.get('evidence'):
                        issue['evidence']=[
                            {'label':'源码文件清单','path':f'/releases/{slug}/source_manifest.json'},
                            {'label':'重建说明','path':f'/releases/{slug}/README_RECONSTRUCTION.md'},
                        ]
        write_json(stage/'data.json',data)
        write_json(stage/'releases/catalog.json',data['release_catalog'])
        write_json(stage/'releases'/slug/'release.json',current)
        files=list_source_files(stage)
        rows=[{'path':p.relative_to(stage).as_posix(),'size_bytes':p.stat().st_size,'sha256':digest(p)} for p in files]
        manifest={'release_version':version,'status':'source_only_pending_model' if args.source_only else 'complete',
                  'file_count':len(rows),'file_count_excludes_manifest':True,'total_bytes_excluding_manifest':sum(r['size_bytes'] for r in rows),
                  'hash_algorithm':'SHA-256','self_hash_exclusions':['source_manifest.json'],'files':rows,
                  'note':'This source manifest does not hash itself. It never contains the enclosing ZIP hash.'}
        write_json(stage/'source_manifest.json',manifest)
        if target.exists():
            if not (target/'source_bundle.json').exists():
                raise FileExistsError('site_source already exists without this builder provenance; preserve it before choosing this output directory.')
            shutil.rmtree(target)
        shutil.move(str(stage),str(target))
    print(json.dumps({'site_source':str(target),'release_version':version,'source_files':manifest['file_count'],
                      'actual_demo_included':not args.source_only,'demo_bytes':demo_source.stat().st_size if not args.source_only else None,
                      'source_manifest':str(target/'source_manifest.json'),'zip_modified':False},ensure_ascii=False))


if __name__=='__main__':
    main()
