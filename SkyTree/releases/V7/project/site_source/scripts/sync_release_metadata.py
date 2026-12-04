"""Generate live release metadata and an ordered upload list AFTER final ZIP.

This writes only the Site checkout and an optional external upload-list file.
It never writes into package/site_source, changes a model, or creates the ZIP.
Use --allow-pending only to prepare source UI while this version is unfinished.
"""
from pathlib import Path
import argparse
import re
from release_metadata import build_data, digest, normalize_version, read_json, write_json

SITE = Path(__file__).resolve().parents[1]

PUBLISH_STAGES=('artifacts','aliases','runtime','release','activate')


def publish_stage(key):
    if key=='data.json':return 'activate'
    if key=='releases/catalog.json' or key.endswith('/release.json'):return 'release'
    if key.endswith('/runtime_manifest.json'):return 'runtime'
    if key.startswith('releases/v'):return 'artifacts'
    return 'aliases'



def virtual_alias_target(key, data):
    """Mirror currentAlias in worker/index.template.js for this release only."""
    prefix='releases/'+data['release_version'].lower()+'/'
    for row in data.get('files',{}).values():
        target=row.get('url','')
        if row.get('latest_url')=='/'+key and isinstance(target,str) and target.startswith('/'+prefix):
            return target.lstrip('/')
    if key=='runtime/runtime_manifest.json':return prefix+'runtime_manifest.json'
    if key=='runtime/navigation.json':return prefix+'navigation.json'
    if key.startswith('runtime/'):return prefix+key
    if key.startswith('exports/'):return prefix+key[len('exports/'):]
    if key.startswith('downloads/'):return prefix+key[len('downloads/'):]
    preview=re.fullmatch(r'previews/(v[1-9][0-9]*)/(.+)',key)
    return 'releases/'+preview[1]+'/previews/'+preview[2] if preview else key


def omit_virtual_aliases(uploads, data):
    """Only omit a physical duplicate whose actual fixed source is scheduled."""
    fixed={row['key']:row for row in uploads if row['key'].startswith('releases/v')}
    keep=[];omitted=[]
    for row in uploads:
        target=virtual_alias_target(row['key'],data)
        peer=fixed.get(target)
        if peer and target!=row['key'] and Path(peer['path']).resolve()==Path(row['path']).resolve():
            omitted.append({'key':row['key'],'backing_key':target,'size_bytes':Path(row['path']).stat().st_size})
        else:keep.append(row)
    return keep,omitted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--version', default='V7')
    parser.add_argument('--zip-metadata', type=Path)
    parser.add_argument('--historical-v3-zip', type=Path)
    parser.add_argument('--notes', type=Path)
    parser.add_argument('--output', type=Path, default=SITE/'data.json')
    parser.add_argument('--upload-list', type=Path)
    parser.add_argument('--allow-pending', action='store_true')
    parser.add_argument('--virtual-current-aliases', action='store_true', help='Omit physical aliases only when this Worker resolves them to the exact same scheduled immutable source file.')
    args = parser.parse_args()
    version = normalize_version(args.version)
    package = args.package.resolve()
    metadata = read_json(args.zip_metadata) if args.zip_metadata else None
    historical_zip = args.historical_v3_zip or package/'history/releases/v3/SkyTree_Blender_Complete.zip'
    if not historical_zip.is_file() and not args.historical_v3_zip:
        historical_zip = None
    data = build_data(package, SITE, version, metadata, 'live', args.notes,
                      historical_archives_ready=bool(historical_zip))
    if data['generation_stage'] == 'in_preparation' and not args.allow_pending:
        raise ValueError('The current package inventory is not this release. Finish its docs stage first, or explicitly prepare a pending UI.')
    catalog = data['release_catalog']
    historical = next((row for row in catalog['releases'] if row.get('version') == 'V3'), None)
    if historical_zip:
        if not historical:
            raise ValueError('No immutable V3 history record is present in this source.')
        if not historical_zip.is_file() or historical_zip.stat().st_size != historical['artifact']['size_bytes'] or digest(historical_zip) != historical['artifact']['sha256']:
            raise ValueError('The supplied historical V3 ZIP is not the retained immutable artifact.')
    release_dir = SITE/'releases'/version.lower()
    current_release = catalog['releases'][0]
    catalog_path = SITE/'releases'/'catalog.json'
    release_path = release_dir/'release.json'
    write_json(args.output, data)
    write_json(catalog_path, catalog)
    write_json(release_path, current_release)
    uploads = []
    def add(path, key):
        path = Path(path)
        if path.is_file() and not any(row['key'] == key for row in uploads):
            uploads.append({'path':str(path.resolve()), 'key':key,'publish_stage':publish_stage(key)})
    for name,row in data['files'].items():
        if name=='runtime_manifest':
            continue
        if row.get('available') and row.get('package_path'):
            add(package/row['package_path'], row['url'].lstrip('/'))
            add(package/row['package_path'], row['latest_url'].lstrip('/'))
    for row in data['geometry_views']+data['videos']:
        add(package/row['package_path'], row['path'].lstrip('/'))
        add(package/row['package_path'], row['latest_url'].lstrip('/'))
        if row.get('thumbnail_package_path'):
            add(package/row['thumbnail_package_path'],row['thumbnail_url'].lstrip('/'))
    for row in data.get('runtime_assets', []):
        add(package/row['package_path'],row['url'].lstrip('/'))
        add(package/row['package_path'],row['latest_url'].lstrip('/'))
    for issue in current_release.get('issues', []):
        for evidence in issue.get('evidence', []):
            if evidence.get('package_path'):
                add(package/evidence['package_path'], evidence['path'].lstrip('/'))
    if metadata:
        archive = Path(metadata['absolute_path'])
        for key in ('url','latest_url'):
            add(archive, data['files']['zip'][key].lstrip('/'))
            add(archive.with_name(archive.name+'.sha256'), data['files']['zip_sha256'][key].lstrip('/'))
        add(release_path, f'releases/{version.lower()}/release.json')
    if historical_zip:
        if historical:
            # The retained archive's original size/hash come from the immutable
            # historical record. The uploader computes its input hash normally.
            add(historical_zip, historical['artifact']['url'].lstrip('/'))
            history_manifest = SITE/'releases'/'v3'/'release.json'
            write_json(history_manifest, historical)
            add(history_manifest, 'releases/v3/release.json')
    runtime=data['files'].get('runtime_manifest',{})
    if runtime.get('available'):
        add(package/runtime['package_path'],runtime['url'].lstrip('/'))
        add(package/runtime['package_path'],runtime['latest_url'].lstrip('/'))
    # Every immutable artifact, including the full ZIP and evidence, precedes
    # mutable aliases and runtime manifests. data.json is the activation key;
    # the Worker keeps the configured previous pages/current aliases until this final write.
    add(catalog_path, 'releases/catalog.json')
    add(args.output, 'data.json')
    omitted=[]
    if args.virtual_current_aliases:
        router=read_json(SITE/'release_router.json')
        if router.get('current_version')!=version:
            raise ValueError('Virtual aliases require the matching current-version Worker routing configuration.')
        uploads,omitted=omit_virtual_aliases(uploads,data)
    uploads.sort(key=lambda row:PUBLISH_STAGES.index(row['publish_stage']))
    if args.upload_list:
        write_json(args.upload_list, {'release_version':version, 'files':uploads,
                   'publication_stages':[{'stage':stage,'files':sum(row['publish_stage']==stage for row in uploads)} for stage in PUBLISH_STAGES],
                   'activation_key':'data.json','activation_last':True,
                   'virtual_current_aliases':args.virtual_current_aliases,'omitted_duplicate_aliases':omitted,'duplicate_bytes_not_uploaded':sum(row['size_bytes'] for row in omitted),
                   'note':'Ordered fixed artifacts → current aliases → runtime manifests → release/catalog → data.json. Any failed upload stops before activation. Worker pages/current resources select the version recorded by data.json.'})
    print({'data_file':str(args.output), 'release_version':version, 'geometry_views':len(data['geometry_views']),
           'videos':len(data['videos']), 'zip_metadata_present':bool(metadata), 'assets_to_upload':len(uploads),'physical_aliases_omitted':len(omitted),'duplicate_bytes_not_uploaded':sum(row['size_bytes'] for row in omitted)})


if __name__ == '__main__':
    main()
