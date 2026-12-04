"""Stream authorized release files into the Site's R2 binding.
Input one JSON line on hidden stdin: {origin, token, files:[{path,key}]}.
For a long batch, use {origin, token, files_manifest:"/absolute/upload-list.json"}
instead. The manifest contains {files:[{path,key}]} and no credentials.
No credentials are written to disk. Each file becomes one complete R2 object.
The list is stably ordered as immutable artifacts, aliases, runtime manifests,
release metadata, and final data.json activation. Optionally set publish_stage
to one of artifacts/aliases/runtime/release/activate to resume that exact stage;
the publisher must complete earlier stages successfully first.
"""
import sys, json, os, hashlib, urllib.request, urllib.parse, urllib.error, concurrent.futures, time
PART_SIZE=16*1024*1024
CLIENT_USER_AGENT='Mozilla/5.0 SkyTreeRelease/1.0'
old=None
try:
    if sys.stdin.isatty():
        import termios
        old=termios.tcgetattr(sys.stdin.fileno()); hidden=termios.tcgetattr(sys.stdin.fileno());hidden[3]&=~termios.ECHO;termios.tcsetattr(sys.stdin.fileno(),termios.TCSADRAIN,hidden)
    print('Ready for release upload JSON on stdin (input is hidden).',flush=True)
    cfg=json.loads(sys.stdin.readline())
finally:
    if old is not None:termios.tcsetattr(sys.stdin.fileno(),termios.TCSADRAIN,old)
origin=cfg['origin'].rstrip('/');token=cfg['token']
if 'files_manifest' in cfg:
    if 'files' in cfg:raise ValueError('Supply files or files_manifest, not both.')
    with open(cfg['files_manifest'],encoding='utf-8') as manifest:
        planned=json.load(manifest)
    cfg['files']=planned['files'] if isinstance(planned,dict) else planned
if not isinstance(cfg.get('files'),list):raise ValueError('A release file list is required.')
PUBLISH_STAGES=('artifacts','aliases','runtime','release','activate')
def publish_stage(key):
    if key=='data.json':return 'activate'
    if key=='releases/catalog.json' or key.endswith('/release.json'):return 'release'
    if key.endswith('/runtime_manifest.json'):return 'runtime'
    if key.startswith('releases/v'):return 'artifacts'
    return 'aliases'
cfg['files'].sort(key=lambda item:PUBLISH_STAGES.index(publish_stage(item['key'])))
if cfg.get('publish_stage'):
    stage=cfg['publish_stage']
    if stage not in PUBLISH_STAGES:raise ValueError('Unsupported publication stage.')
    cfg['files']=[item for item in cfg['files'] if publish_stage(item['key'])==stage]
    if not cfg['files']:raise ValueError('The selected publication stage contains no files.')
print(json.dumps({'publication_stage':cfg.get('publish_stage','all'),'files':len(cfg['files']),
                  'data_json_activation_last':not cfg['files'] or cfg['files'][-1]['key']=='data.json' or not any(item['key']=='data.json' for item in cfg['files'])}),flush=True)
def call(op,key,method='POST',data=None,params=None,sha=None):
    q={'key':key};q.update(params or {})
    headers={'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream','User-Agent':CLIENT_USER_AGENT}
    if sha:headers['X-File-SHA256']=sha
    if isinstance(data,dict):data=json.dumps(data).encode();headers['Content-Type']='application/json'
    req=urllib.request.Request(origin+'/__upload/'+op+'?'+urllib.parse.urlencode(q),data=data,method=method,headers=headers)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=180) as r:return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code<500 or attempt==3:raise RuntimeError(f'Upload {op} {key}: HTTP {e.code}: '+e.read().decode()[:300])
            time.sleep(min(2**attempt,8))
        except (TimeoutError,urllib.error.URLError):
            if attempt==3:raise
            time.sleep(min(2**attempt,8))
def part(path,key,upload_id,index):
    with open(path,'rb') as f:f.seek(index*PART_SIZE);data=f.read(PART_SIZE)
    return call('part',key,'PUT',data,{'uploadId':upload_id,'partNumber':index+1})
for item in cfg['files']:
    path=item['path'];key=item['key'];size=os.path.getsize(path);h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    sha=h.hexdigest()
    # A versioned object is write-once. Repeated uploads may reuse it only when
    # the server's recorded SHA-256 matches these exact bytes; never overwrite
    # an existing historical artifact with a new model under the same version.
    if key.startswith('releases/v'):
        request=urllib.request.Request(origin+'/'+urllib.parse.quote(key,safe='/'),method='HEAD',headers={'User-Agent':CLIENT_USER_AGENT})
        try:
            with urllib.request.urlopen(request,timeout=60) as existing:
                remote_sha=existing.headers.get('X-File-SHA256')
                if remote_sha!=sha:
                    raise RuntimeError('Immutable release key has different or unknown bytes: '+key)
                print(json.dumps({'reused_immutable_asset':key,'bytes':size,'sha256':sha},ensure_ascii=False),flush=True)
                continue
        except urllib.error.HTTPError as error:
            if error.code!=404:raise
    print(json.dumps({'uploading':key,'bytes':size},ensure_ascii=False),flush=True)
    if size<=PART_SIZE:
        with open(path,'rb') as f:result=call('put',key,'PUT',f.read(),sha=sha)
    else:
        init=call('init',key,sha=sha);upload_id=init['uploadId'];count=(size+PART_SIZE-1)//PART_SIZE
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
                parts=list(ex.map(lambda n:part(path,key,upload_id,n),range(count)))
            result=call('complete',key,data={'parts':parts},params={'uploadId':upload_id})
        except BaseException:
            call('abort',key,params={'uploadId':upload_id});raise
    print(json.dumps({'uploaded':key,'bytes':result.get('size'),'sha256':sha,'url':origin+'/'+key},ensure_ascii=False),flush=True)
