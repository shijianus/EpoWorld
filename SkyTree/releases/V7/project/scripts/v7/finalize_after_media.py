"""Complete packaging after the active, sequential media producer finishes.

This is an ordered build continuation, not an acceptance or benchmark suite.
It never modifies the native Master and never performs remote publication.
Use the actual Sites source checkout, whose metadata is assembled only after
the final ZIP has closed. No credential is accepted or written by this script.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT.parent/'working'
WORK.mkdir(exist_ok=True)
EXPECTED = {'key_beauty','preset_comparisons','walk_structure','state_changes','structure_8k','beauty_8k'}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--site-checkout', required=True, type=Path)
parser.add_argument('--zip', required=True, type=Path)
args = parser.parse_args()
checkout = args.site_checkout.resolve()
archive = args.zip.resolve()
record_path = ROOT.parent/'assembly_v7.json'
records = []

while True:
    queue = ROOT/'reports/v7/media_queue.json'
    try:
        jobs = json.loads(queue.read_text()).get('jobs',[]) if queue.is_file() else []
    except json.JSONDecodeError:
        time.sleep(2)
        continue
    failed = [job for job in jobs if job.get('exit_code')]
    if failed:
        raise RuntimeError('The actual media producer stopped: '+json.dumps(failed))
    if EXPECTED.issubset({job['job'] for job in jobs if job.get('exit_code') == 0}):
        break
    time.sleep(5)

environment = dict(os.environ)
environment['LP_NUM_THREADS'] = '4'
environment['OMP_NUM_THREADS'] = '8'

def run(name, command, cwd=ROOT):
    started = time.monotonic()
    print('V7_ASSEMBLY_START',name,flush=True)
    with (WORK/('assembly_'+name+'.log')).open('w') as log:
        result = subprocess.run(command,cwd=cwd,env=environment,stdout=log,stderr=subprocess.STDOUT)
    records.append({'step':name,'command':command,'cwd':str(cwd),'exit_code':result.returncode,
                    'elapsed_seconds':round(time.monotonic()-started,3)})
    record_path.write_text(json.dumps({'version':'V7','steps':records},ensure_ascii=False,indent=2)+'\n')
    print('V7_ASSEMBLY_FINISH',name,result.returncode,records[-1]['elapsed_seconds'],flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)

run('neutral_views',['blender','-b','SkyTree_Master.blend','-t','8','--python-exit-code','1',
                    '-P','scripts/v7/produce_structure_views.py','--','--threads','8'])
run('web_thumbnails',['python3','scripts/v7/make_web_thumbnails.py'])
run('release_documents',['python3','scripts/v7/write_release_docs.py'])
run('initial_inventory',['python3','scripts/package_v7_release.py'])
run('site_source',['python3','scripts/bundle_site_source.py','--package',str(ROOT),'--version','V7'],checkout)
run('complete_zip',['python3','scripts/package_v7_release.py','--zip',str(archive)])
# Package bytes are now frozen. Metadata and Worker outputs stay outside it.
run('site_metadata',['python3','scripts/sync_release_metadata.py','--package',str(ROOT),'--version','V7',
                    '--zip-metadata',str(archive.parent/'zip_release_v7.json'),
                    '--upload-list',str(archive.parent/'site_uploads_v7.json'),
                    '--virtual-current-aliases'],checkout)
run('site_worker',['python3','scripts/build_worker.py'],checkout)
print('V7_ASSEMBLY_COMPLETE',str(archive),flush=True)
