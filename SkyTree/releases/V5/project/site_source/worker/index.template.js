const SITE_HTML = __SITE_HTML__;
const VIEWER_HTML = __VIEWER_HTML__;
const FILE_PREFIXES = ['downloads/','previews/','exports/','runtime/'];
function versionedKey(key){return /^releases\/v[1-9][0-9]*\/[A-Za-z0-9_.\/-]+$/.test(key);}
function validKey(key){return (key==='data.json'||key==='releases/catalog.json'||FILE_PREFIXES.some(p=>key.startsWith(p))||versionedKey(key))&&key.length<300&&!key.includes('\\')&&!key.split('/').some(p=>p===''||p==='.'||p==='..')&&!/[\x00-\x1f]/.test(key);}
function cachePolicy(key){return versionedKey(key)?'public, max-age=31536000, immutable':key==='data.json'||key==='releases/catalog.json'||(key.startsWith('exports/')||key.startsWith('runtime/'))?'no-store':key.startsWith('downloads/')?'public, max-age=0, must-revalidate':'public, max-age=86400';}
function contentType(k){const ext=k.split('.').pop().toLowerCase();return ({html:'text/html; charset=utf-8',json:'application/json; charset=utf-8',md:'text/markdown; charset=utf-8',txt:'text/plain; charset=utf-8',sha256:'text/plain; charset=utf-8',jpg:'image/jpeg',jpeg:'image/jpeg',png:'image/png',webp:'image/webp',mp4:'video/mp4',glb:'model/gltf-binary',zip:'application/zip',blend:'application/octet-stream'})[ext]||'application/octet-stream';}
function json(v,status=200){return Response.json(v,{status,headers:{'Cache-Control':'no-store'}});}
function doc(body){return new Response(body,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'strict-origin-when-cross-origin'}});}
export default {
 async fetch(request,env){
  const u=new URL(request.url);
  try {
   if(u.pathname.startsWith('/__upload/')){
    if(!env.UPLOAD_TOKEN||request.headers.get('Authorization')!=='Bearer '+env.UPLOAD_TOKEN)return new Response('Not found',{status:404});
    if(!env.BUCKET)return json({error:'Missing R2 binding BUCKET'},503);
    const key=u.searchParams.get('key')||'';if(!validKey(key))return json({error:'Invalid release asset key'},400);
    const op=u.pathname.slice('/__upload/'.length);
    const httpMetadata={contentType:contentType(key),cacheControl:cachePolicy(key)};
    const customMetadata={sha256:request.headers.get('X-File-SHA256')||''};
    if(versionedKey(key)&&['put','init','complete'].includes(op)){
     const existing=await env.BUCKET.head(key);
     if(existing)return json({error:'Immutable release asset already exists',key,size:existing.size,sha256:existing.customMetadata?.sha256||null},409);
    }
    if(op==='put'&&request.method==='PUT'){const result=await env.BUCKET.put(key,request.body,{httpMetadata,customMetadata});return json({key,size:result.size,etag:result.etag});}
    if(op==='init'&&request.method==='POST'){const upload=await env.BUCKET.createMultipartUpload(key,{httpMetadata,customMetadata});return json({key:upload.key,uploadId:upload.uploadId});}
    const uploadId=u.searchParams.get('uploadId');if(!uploadId)return json({error:'uploadId required'},400);
    const upload=env.BUCKET.resumeMultipartUpload(key,uploadId);
    if(op==='part'&&request.method==='PUT'){const partNumber=Number(u.searchParams.get('partNumber'));if(!Number.isInteger(partNumber)||partNumber<1||partNumber>10000)return json({error:'Invalid part'},400);const part=await upload.uploadPart(partNumber,request.body);return json(part);}
    if(op==='complete'&&request.method==='POST'){const body=await request.json();const complete=await upload.complete(body.parts);return json({key,size:complete.size,etag:complete.etag});}
    if(op==='abort'&&request.method==='POST'){await upload.abort();return json({aborted:true});}
    return json({error:'Unsupported operation'},405);
   }
   if(request.method!=='GET'&&request.method!=='HEAD')return new Response('Method not allowed',{status:405,headers:{Allow:'GET, HEAD'}});
   if(u.pathname==='/')return request.method==='HEAD'?new Response(null,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}}):doc(SITE_HTML);
   if(u.pathname==='/viewer.html')return request.method==='HEAD'?new Response(null,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}}):doc(VIEWER_HTML);
   if(u.pathname==='/releases'||u.pathname==='/releases/')return Response.redirect(u.origin+'/#releases',302);
   const key=decodeURIComponent(u.pathname.slice(1));if(!validKey(key))return new Response('Not found',{status:404});
   if(!env.BUCKET)return new Response('Release storage is unavailable',{status:503});
   const meta=await env.BUCKET.head(key);if(!meta)return new Response('Release asset not found',{status:404});
   const headers=new Headers();meta.writeHttpMetadata(headers);headers.set('Content-Type',contentType(key));headers.set('ETag',meta.httpEtag);headers.set('Accept-Ranges','bytes');headers.set('X-Content-Type-Options','nosniff');
   headers.set('Cache-Control',cachePolicy(key));
   if(meta.customMetadata?.sha256)headers.set('X-File-SHA256',meta.customMetadata.sha256);
   if(/\.(zip|blend)$/i.test(key)||((key.startsWith('downloads/')||versionedKey(key))&&/\.html$/i.test(key)))headers.set('Content-Disposition','attachment; filename="'+key.split('/').pop()+'"');
   if(request.headers.get('If-None-Match')===meta.httpEtag)return new Response(null,{status:304,headers});
   let status=200,range,offset=0,length=meta.size;
   const rh=request.headers.get('Range');
   if(rh){const m=/^bytes=(\d*)-(\d*)$/.exec(rh);if(!m||(!m[1]&&!m[2]))return new Response('Unsupported range',{status:416,headers:{'Content-Range':'bytes */'+meta.size}});if(m[1]){offset=Number(m[1]);const end=m[2]?Math.min(Number(m[2]),meta.size-1):meta.size-1;length=end-offset+1;}else{length=Math.min(Number(m[2]),meta.size);offset=meta.size-length;}if(offset<0||offset>=meta.size||length<1)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+meta.size}});range={offset,length};status=206;headers.set('Content-Range',`bytes ${offset}-${offset+length-1}/${meta.size}`);}
   headers.set('Content-Length',String(length));if(request.method==='HEAD')return new Response(null,{status,headers});
   const object=await env.BUCKET.get(key,range?{range}:{});if(!object)return new Response('Not found',{status:404});
   return new Response(object.body,{status,headers});
  }catch(e){return json({error:'Release request failed',message:String(e.message||e)},500);}
 }
};
