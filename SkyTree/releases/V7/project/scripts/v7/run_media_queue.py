"""Execute the actual V7 release media jobs sequentially, never in parallel.

The log and job record describe production, not device FPS benchmarking.
"""
import argparse,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
LOGS=ROOT.parent/'media_logs';LOGS.mkdir(exist_ok=True)
JOBS=[
 ('key_beauty',['--job','key','--engine','CYCLES','--samples','64']),
 ('preset_comparisons',['--job','presets','--engine','CYCLES','--samples','16']),
 ('walk_structure',['--job','walk','--engine','BLENDER_WORKBENCH','--walk-seconds','20']),
 ('state_changes',['--job','states','--engine','CYCLES','--samples','8']),
 ('structure_8k',['--job','structure8k']),
 ('beauty_8k',['--job','beauty8k','--engine','CYCLES','--samples','16']),
]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--job',choices=['all']+[x[0] for x in JOBS],default='all')
args=parser.parse_args()
record_path=ROOT/'reports/v7/media_queue.json'
records=json.loads(record_path.read_text()).get('jobs',[]) if args.job!='all' and record_path.exists() else []
for name,arguments in JOBS:
 if args.job!='all' and name!=args.job:continue
 command=['blender','-b','SkyTree_Master.blend','-t','8','--python-exit-code','1','-P','scripts/v7/produce_media.py','--',*arguments,'--threads','8']
 env=dict(os.environ);env['LP_NUM_THREADS']='4';env['OMP_NUM_THREADS']='8'
 started=time.monotonic();print('V7_MEDIA_JOB_START',name,flush=True)
 with (LOGS/(name+'.log')).open('w') as log:result=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
 records=[item for item in records if item['job']!=name]
 records.append({'job':name,'command':command,'exit_code':result.returncode,'elapsed_seconds':round(time.monotonic()-started,3)})
 record_path.write_text(json.dumps({'version':'V7','jobs':records},ensure_ascii=False,indent=2)+'\n')
 print('V7_MEDIA_JOB_FINISH',name,result.returncode,records[-1]['elapsed_seconds'],flush=True)
 if result.returncode:raise SystemExit(result.returncode)
print('V7_MEDIA_QUEUE_COMPLETE',flush=True)
