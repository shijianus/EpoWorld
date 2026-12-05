"""Sequential production queue for the final V4 native-scene media.

Run with host Python after starting render_release.py --job keys.
It waits for the six key-image production entries, then renders bounded jobs.
No environment preflight, scene reimport test, or acceptance pass is run.
"""
from pathlib import Path
import json, os, subprocess, time

ROOT=Path(__file__).resolve().parents[2]
REPORTS=ROOT/'reports/v4'
LOGS=ROOT.parent
deadline=time.monotonic()+3600
while True:
    try:
        data=json.loads((REPORTS/'media_keys.json').read_text())
        if len(data.get('items',[]))==6:break
    except (FileNotFoundError,json.JSONDecodeError):pass
    if time.monotonic()>deadline:raise TimeoutError('The six key images have not finished.')
    time.sleep(5)
neutral=REPORTS/'media_neutral.json'
if neutral.is_file():
    n=json.loads(neutral.read_text())
    for item in n['items']:item['neutral_geometry_preview']=True
    neutral.write_text(json.dumps(n,ensure_ascii=False,indent=2)+'\n')
time.sleep(3)
environment=dict(os.environ,LP_NUM_THREADS='4',OMP_NUM_THREADS='4')
for job in ('neutral','hero8k','presets','walk','transitions'):
    started=time.monotonic()
    print('START_V4_MEDIA_JOB',job,flush=True)
    with (LOGS/('render_'+job+'_v4.log')).open('w') as logfile:
        subprocess.run(['blender','-b','SkyTree_Master.blend','-t','6','--python-exit-code','1','-P','scripts/v4/render_release.py','--','--job',job],cwd=ROOT,env=environment,stdout=logfile,stderr=subprocess.STDOUT,check=True)
    print('FINISHED_V4_MEDIA_JOB',job,round(time.monotonic()-started,3),flush=True)
    subprocess.run(['python3','scripts/v4/collect_media.py'],cwd=ROOT,check=True)
print('V4_ALL_MEDIA_JOBS_COMPLETED',flush=True)
