'use strict';
// SkyTree V7. Native WebGL 2, no external libraries. Geometry is supplied by
// the runtime manifest; every quality button selects a different real export.
const $=id=>document.getElementById(id),text=(id,v)=>{if($(id))$(id).textContent=v;};
const canvas=$('c'),coarse=matchMedia('(pointer:coarse)').matches;
const mobileDevice=coarse&&Math.min(innerWidth,innerHeight)<900;
const gl=canvas.getContext('webgl2',{antialias:!mobileDevice,alpha:false,powerPreference:mobileDevice?'low-power':'high-performance'});
const OFFLINE=!!$('skytree-manifest'),QUALITY={
 mobile:{label:'手机低档',shadowSize:0,shadowRange:30,maxPixels:900000,dpr:1,cell:12,mergeVertices:65000,distance:105,propDistance:55,loadDistance:65,unloadDistance:95,fog:.0065},
 standard:{label:'普通',shadowSize:1024,shadowRange:32,maxPixels:2073600,dpr:1.25,cell:12,mergeVertices:100000,distance:175,propDistance:95,loadDistance:105,unloadDistance:145,fog:.0045},
 high:{label:'高',shadowSize:2048,shadowRange:40,maxPixels:3686400,dpr:1.6,cell:10,mergeVertices:120000,distance:250,propDistance:150,loadDistance:160,unloadDistance:205,fog:.003},
 ultra:{label:'超高',shadowSize:2048,shadowRange:48,maxPixels:8294400,dpr:2,cell:10,mergeVertices:140000,distance:360,propDistance:240,loadDistance:230,unloadDistance:290,fog:.0023}
};
let quality=OFFLINE?'mobile':(mobileDevice?'mobile':'standard'),qualitySettings=QUALITY[quality],manifest=null,navigation=null;
let generation=0,zones=new Map(),loadQueue=[],activeLoads=0,loaded=false,contextLost=false,manualFile=null;
let program,skyProgram,skyVao,U={},S={},maxCanvasSize=4096,frameDrawcalls=0,frameTriangles=0,culledBatches=0;
let mode='orbit',orbit={target:[0,16,0],distance:78,yaw:0,pitch:.20},walker={position:[0,1.6,28],yaw:0,pitch:0};
let initialWalkPending=false;
let autoOrbit=false,cameraMove=null,tourTime=0,tourPlaying=false,navReady=false,keys=new Set(),pointers=new Map(),joystick={x:0,y:0,id:null};
let lastTime=0,lastRender=0,lastStream=0,lastHud=0,fpsStart=0,fpsFrames=0,displayFps=0,adaptiveScale=1,frameEMA=16,adaptTime=0,interactedAt=0;
let lastEye=[0,30,76],lastForward=[0,-.2,-1],lastVP=null,frustum=[],inputLocked=false,lookDragging=false;
let shadowProgram,shadowFBO=null,shadowTexture=null,shadowVP=null,shadowAnchor=null,shadowDirty=true,shadowSize=0,D={};
const texturePool=new Map();
let perfRecord=null,perfDownloadURL=null,restoreQuality=null;
let sourceBytes=0,visible=true,zoneMessage='',lastLoadError='',movementNotice='',tourSamples=[];
let goldMix=0,goldTarget=0,goldAnimation=null;
const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)').matches;
const I=()=>new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t;
const norm=v=>{let l=Math.hypot(...v)||1;return v.map(x=>x/l)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const sub=(a,b)=>a.map((v,i)=>v-b[i]),distance3=(a,b)=>Math.hypot(...sub(a,b));
const yieldFrame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
function mul(a,b){let o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)o[c*4+r]+=a[k*4+r]*b[c*4+k];return o}
function nodeMatrix(n){if(n.matrix)return new Float32Array(n.matrix);let [x,y,z,w]=n.rotation||[0,0,0,1],s=n.scale||[1,1,1],t=n.translation||[0,0,0];return new Float32Array([(1-2*y*y-2*z*z)*s[0],(2*x*y+2*w*z)*s[0],(2*x*z-2*w*y)*s[0],0,(2*x*y-2*w*z)*s[1],(1-2*x*x-2*z*z)*s[1],(2*y*z+2*w*x)*s[1],0,(2*x*z+2*w*y)*s[2],(2*y*z-2*w*x)*s[2],(1-2*x*x-2*y*y)*s[2],0,...t,1])}
function determinant(m){return m[0]*(m[5]*m[10]-m[9]*m[6])-m[4]*(m[1]*m[10]-m[9]*m[2])+m[8]*(m[1]*m[6]-m[5]*m[2])}
function normalMatrix(m){let a=m[0],b=m[4],c=m[8],d=m[1],e=m[5],f=m[9],g=m[2],h=m[6],i=m[10],det=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g);if(Math.abs(det)<1e-20)return new Float32Array([1,0,0,0,1,0,0,0,1]);return new Float32Array([(e*i-f*h)/det,(c*h-b*i)/det,(b*f-c*e)/det,(f*g-d*i)/det,(a*i-c*g)/det,(c*d-a*f)/det,(d*h-e*g)/det,(b*g-a*h)/det,(a*e-b*d)/det])}
function viewMatrix(eye,to){let z=norm(sub(eye,to)),x=norm(cross([0,1,0],z)),y=cross(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1])}
function perspective(aspect){let horizontal=(mode==='orbit'?58:65)*Math.PI/180,f=aspect/Math.tan(horizontal/2),n=.075,fa=600;return new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0])}
const emptyBounds=()=>({min:[Infinity,Infinity,Infinity],max:[-Infinity,-Infinity,-Infinity]});
function expandBounds(a,b){for(let i=0;i<3;i++){a.min[i]=Math.min(a.min[i],b.min[i]);a.max[i]=Math.max(a.max[i],b.max[i]);}return a}
const boundsCenter=b=>b.min.map((v,i)=>(v+b.max[i])/2),boundsRadius=b=>Math.hypot(...b.max.map((v,i)=>(v-b.min[i])/2));
function transformBounds(b,m){let o=emptyBounds();for(let mask=0;mask<8;mask++){const v=[0,1,2].map(i=>(mask&(1<<i))?b.max[i]:b.min[i]),w=[0,1,2].map(i=>m[i]*v[0]+m[4+i]*v[1]+m[8+i]*v[2]+m[12+i]);expandBounds(o,{min:w,max:w});}return o}
function asBounds(b){return Array.isArray(b)&&b.length===2?{min:b[0],max:b[1]}:b;}
function insideBounds(p,b,margin=0){b=asBounds(b);return b&&p.every((v,i)=>v>=b.min[i]-margin&&v<=b.max[i]+margin)}
function distanceBounds(p,b){b=asBounds(b);if(!b)return 0;return Math.hypot(...p.map((v,i)=>Math.max(b.min[i]-v,0,v-b.max[i])))}
function updateFrustum(m){frustum=[];for(let axis=0;axis<3;axis++)for(let sign of [-1,1]){let p=[0,1,2,3].map(k=>m[k*4+3]+sign*m[k*4+axis]),l=Math.hypot(p[0],p[1],p[2]);frustum.push(p.map(v=>v/l));}}
function sphereVisible(center,radius){return frustum.every(p=>p[0]*center[0]+p[1]*center[1]+p[2]*center[2]+p[3]>=-radius)}
function cancelled(){let e=Error('资源请求已取消');e.aborted=true;return e}
function dispose(resources){if(!gl||!resources)return;for(let b of resources.buffers)gl.deleteBuffer(b);for(let v of resources.vaos)gl.deleteVertexArray(v);for(let t of resources.textures)gl.deleteTexture(t);for(const key of resources.textureKeys||[]){const item=texturePool.get(key);if(item&&--item.references<=0){gl.deleteTexture(item.texture);texturePool.delete(key)}}}
function setZoneProgress(s){zoneMessage=s;text('loadtext',s);}
function shader(type,src){let s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)){let error=gl.getShaderInfoLog(s);gl.deleteShader(s);throw Error(error)}return s}
function linkProgram(vs,fs){let p=gl.createProgram(),v=shader(gl.VERTEX_SHADER,vs),f=shader(gl.FRAGMENT_SHADER,fs);gl.attachShader(p,v);gl.attachShader(p,f);gl.linkProgram(p);gl.deleteShader(v);gl.deleteShader(f);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p}
function initGL(){
 if(!gl)throw Error('当前浏览器需要支持 WebGL 2。完整工程可在 Blender 打开。');
 maxCanvasSize=Math.min(8192,gl.getParameter(gl.MAX_RENDERBUFFER_SIZE));
 program=linkProgram(`#version 300 es
precision highp float;
layout(location=0)in vec3 p;layout(location=1)in vec3 n;layout(location=2)in vec2 uv;
layout(location=3)in vec4 i0;layout(location=4)in vec4 i1;layout(location=5)in vec4 i2;layout(location=6)in vec4 i3;
layout(location=7)in vec3 j0;layout(location=8)in vec3 j1;layout(location=9)in vec3 j2;layout(location=10)in float hand;layout(location=11)in vec4 vertexColor;
uniform mat4 vp;out vec3 N;out vec3 W;out vec2 Uv;out vec4 VC;flat out float H;
void main(){mat4 world=mat4(i0,i1,i2,i3);vec4 w=world*vec4(p,1.);W=w.xyz;N=mat3(j0,j1,j2)*n;Uv=uv;VC=vertexColor;H=hand;gl_Position=vp*w;}
`, `#version 300 es
precision highp float;
in vec3 N;in vec3 W;in vec2 Uv;in vec4 VC;flat in float H;
uniform vec4 color;uniform vec3 emission;uniform vec3 eye;uniform sampler2D tex;uniform bool hasTex;uniform bool hasNormal;
uniform float alphaCut;uniform float roughness;uniform float metallic;uniform float fogDensity;uniform int surfaceCode;
uniform float goldMix;uniform bool mainTreeLeaf;uniform vec4 goldenCrown;
uniform vec4 roomLights[4];uniform vec3 roomLightColors[4];uniform int roomLightCount;uniform bool localRoomSurface;
uniform mat4 shadowVP;uniform sampler2D shadowTex;uniform bool shadowEnabled;uniform float shadowTexel;uniform bool groundMaterial;
out vec4 outColor;
vec3 toSRGB(vec3 c){return mix(12.92*c,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(vec3(.0031308),c));}
float sunVisibility(vec3 n){
 if(!shadowEnabled)return 1.;vec4 sc=shadowVP*vec4(W+n*.035,1.);vec3 q=sc.xyz/sc.w*.5+.5;
 if(any(lessThan(q,vec3(0.)))||any(greaterThan(q,vec3(1.))))return 1.;
 float bias=.0007+.0011*(1.-max(dot(n,normalize(vec3(-.52,.83,.43))),0.)),sum=0.;
 for(int x=0;x<2;x++)for(int y=0;y<2;y++){vec2 o=(vec2(float(x),float(y))-.5)*shadowTexel*1.7;sum+=step(q.z-bias,texture(shadowTex,q.xy+o).r);}
 return sum*.25;
}
void main(){
 vec4 surface=hasTex?texture(tex,Uv):vec4(1.);vec4 base=color*VC*surface;if(base.a<alphaCut)discard;
 if(mainTreeLeaf){float value=clamp(dot(base.rgb,vec3(.2126,.7152,.0722))*2.2,.40,1.);vec3 golden=vec3(.98,.59,.075)*(.52+.48*value);base.rgb=mix(base.rgb,golden,goldMix);}
 vec3 n=hasNormal?normalize(N):normalize(cross(dFdx(W),dFdy(W)));if((gl_FrontFacing?1.:-1.)*H<0.)n=-n;
 vec3 L=normalize(vec3(-.52,.83,.43)),V=normalize(eye-W);float nl=dot(n,L),hemi=.5+.5*n.y;
 float band=.24+.76*smoothstep(-.18,.92,nl);
 vec3 ambient=mix(vec3(.25,.29,.23),vec3(.45,.53,.51),hemi);
 bool room=localRoomSurface&&length(W.xz)<3.85&&W.y>.45&&W.y<4.7;
 if(room)ambient=mix(vec3(.23,.205,.16),vec3(.34,.32,.265),hemi);
 float vis=sunVisibility(n);vec3 sun=vec3(1.04,.84,.60)*band*mix(.34,1.,vis);
 float rim=pow(1.-max(dot(n,V),0.),3.)*smoothstep(-.1,.7,nl);
 vec3 c=base.rgb*(ambient+sun*.60)*(1.-metallic*.32)+vec3(.21,.27,.16)*rim*.09+emission*.70;
 float materialRough=clamp(roughness+(dot(surface.rgb,vec3(.333333))-.94)*.27,.16,1.);
 // Paper art carries complete colours, not a greyscale roughness signal.
 if(surfaceCode==6)materialRough=clamp(roughness,.16,1.);
 float specAmount=.035;
 if(surfaceCode==3||surfaceCode==6||surfaceCode==8||surfaceCode==12)specAmount=.007;
 else if(surfaceCode==1||surfaceCode==2||surfaceCode==4)specAmount=.020;
 else if(surfaceCode==5)specAmount=.095;
 else if(surfaceCode==9)specAmount=.19;
 float spec=pow(max(dot(n,normalize(L+V)),0.),mix(145.,8.,materialRough))*specAmount*max(nl,0.);
 c+=mix(vec3(.94,.87,.70),base.rgb,metallic)*spec*vis;
 if(surfaceCode==7){float back=pow(max(dot(-L,V),0.),3.)*(1.-max(nl,0.));c+=base.rgb*vec3(.64,.83,.39)*(.09*back+.025)*mix(.55,1.,vis);}
 // Golden state is a main-crown material transition plus a bounded artistic
 // warm-fill approximation. It is not shadowed emission or native GI.
 if(mainTreeLeaf)c+=vec3(1.,.55,.065)*(.20+.10*max(n.y,0.))*goldMix;
 else if(!room&&goldMix>.0001){vec3 toCrown=goldenCrown.xyz-W;float rr=max(goldenCrown.w,1.);float radial=length(toCrown.xz)/rr;float nearTree=exp(-radial*radial*1.8);float belowCrown=1.-smoothstep(goldenCrown.y, goldenCrown.y+rr*.7,W.y);float wrap=clamp((dot(n,normalize(toCrown+vec3(.001)))+.25)/1.25,0.,1.);c+=base.rgb*vec3(1.,.56,.13)*(.26*goldMix*nearTree*belowCrown*wrap);}
 if(room){
  for(int i=0;i<4;i++){if(i>=roomLightCount)break;vec3 delta=roomLights[i].xyz-W;float r=length(delta);vec3 ll=delta/max(r,.001);float wrap=clamp((dot(n,ll)+.18)/1.18,0.,1.);float falloff=roomLights[i].w/(1.+.48*r*r);c+=base.rgb*roomLightColors[i]*falloff*wrap;}
 }
 if(!shadowEnabled&&groundMaterial){vec2 r=W.xz/vec2(18.,15.);float canopy=.14*exp(-dot(r,r))*smoothstep(.45,.85,n.y);c*=1.-canopy;}
 float dist=length(W-eye),heightFactor=mix(1.1,.55,smoothstep(0.,35.,W.y));
 float haze=1.-exp(-fogDensity*dist*heightFactor);haze=clamp(haze,0.,.88);
 c=mix(c,vec3(.64,.73,.64),haze);c=c/(vec3(1.)+.22*c);
 outColor=vec4(clamp(toSRGB(c),0.,1.),base.a);
}`);
 for(const name of ['vp','color','emission','eye','tex','hasTex','hasNormal','alphaCut','roughness','metallic','fogDensity','shadowVP','shadowTex','shadowEnabled','shadowTexel','groundMaterial','surfaceCode','roomLights[0]','roomLightColors[0]','roomLightCount','localRoomSurface','goldMix','mainTreeLeaf','goldenCrown'])U[name]=gl.getUniformLocation(program,name);
 skyProgram=linkProgram(`#version 300 es
precision highp float;out vec2 Q;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));Q=p;gl_Position=vec4(p*2.-1.,1.,1.);}
`,`#version 300 es
precision highp float;in vec2 Q;out vec4 C;uniform vec3 forward;uniform vec3 right;uniform vec3 up;uniform vec2 fovScale;
void main(){vec2 q=Q*2.-1.;vec3 d=normalize(forward+right*q.x*fovScale.x+up*q.y*fovScale.y);float h=clamp(d.y*.65+.30,0.,1.);
 vec3 c=mix(vec3(.88,.86,.71),vec3(.40,.68,.76),pow(h,.65));vec3 sun=normalize(vec3(-.52,.83,.43));float sd=max(dot(d,sun),0.);
 c+=vec3(.22,.14,.045)*pow(sd,28.)+vec3(.30,.24,.11)*smoothstep(.9982,.9996,sd);
 float cloud=sin(d.x*17.+d.z*8.)*.27+sin(d.z*29.-d.x*11.)*.15+sin(d.x*39.+d.z*27.)*.07;
 cloud=smoothstep(.22,.37,cloud)*smoothstep(.02,.12,d.y)*(1.-smoothstep(.42,.75,d.y));c=mix(c,vec3(.96,.94,.83),cloud*.42);
 C=vec4(clamp(c,0.,1.),1.);}`);
 for(const name of ['forward','right','up','fovScale'])S[name]=gl.getUniformLocation(skyProgram,name);
 shadowProgram=linkProgram(`#version 300 es
precision highp float;layout(location=0)in vec3 p;layout(location=2)in vec2 uv;layout(location=3)in vec4 i0;layout(location=4)in vec4 i1;layout(location=5)in vec4 i2;layout(location=6)in vec4 i3;layout(location=11)in vec4 vertexColor;
uniform mat4 lightVP;out vec2 Uv;out float A;void main(){Uv=uv;A=vertexColor.a;gl_Position=lightVP*mat4(i0,i1,i2,i3)*vec4(p,1.);}
`,`#version 300 es
precision highp float;in vec2 Uv;in float A;uniform sampler2D tex;uniform bool hasTex;uniform float alphaCut;uniform float alpha;
void main(){float a=alpha*A;if(hasTex)a*=texture(tex,Uv).a;if(a<alphaCut)discard;}`);
 for(const n of ['lightVP','tex','hasTex','alphaCut','alpha'])D[n]=gl.getUniformLocation(shadowProgram,n);
 skyVao=gl.createVertexArray();gl.enable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);resetShadow();
}

function resetShadow(){
 shadowVP=I();
 if(shadowFBO)gl.deleteFramebuffer(shadowFBO);if(shadowTexture)gl.deleteTexture(shadowTexture);shadowFBO=shadowTexture=null;shadowSize=qualitySettings.shadowSize;shadowAnchor=null;shadowDirty=true;
 if(!shadowSize)return;shadowTexture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,shadowTexture);gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT24,shadowSize,shadowSize,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 shadowFBO=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFBO);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,shadowTexture,0);gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
}
function renderShadow(eye){
 if(!shadowTexture||!shadowFBO){shadowDirty=false;return;}let center=mode==='orbit'?orbit.target:[eye[0],9,eye[2]];center=[Math.round(center[0]/2)*2,9,Math.round(center[2]/2)*2];
 if(!shadowDirty&&shadowAnchor&&distance3(center,shadowAnchor)<2.5)return;shadowDirty=false;shadowAnchor=center;
 const L=norm([-.52,.83,.43]),lightEye=center.map((v,i)=>v+L[i]*85),range=qualitySettings.shadowRange,near=1,far=180;
 const ortho=new Float32Array([1/range,0,0,0,0,1/range,0,0,0,0,-2/(far-near),0,0,0,-(far+near)/(far-near),1]);shadowVP=mul(ortho,viewMatrix(lightEye,center));
 const oldPlanes=frustum;updateFrustum(shadowVP);gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFBO);gl.viewport(0,0,shadowSize,shadowSize);gl.colorMask(false,false,false,false);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.clear(gl.DEPTH_BUFFER_BIT);gl.useProgram(shadowProgram);gl.uniformMatrix4fv(D.lightVP,false,shadowVP);gl.uniform1i(D.tex,0);
 for(const zone of zones.values())if(zone.status==='loaded')for(const d of zone.opaque){if(!sphereVisible(d.center,d.radius))continue;gl.bindVertexArray(d.vao);gl.uniform1i(D.hasTex,!!d.texture);gl.uniform1f(D.alphaCut,d.cut);gl.uniform1f(D.alpha,d.color[3]);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,d.texture);if(d.indexType!==null)gl.drawElementsInstanced(d.mode,d.count,d.indexType,d.indexOffset,d.instanceCount);else gl.drawArraysInstanced(d.mode,0,d.count,d.instanceCount);frameDrawcalls++;}
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.colorMask(true,true,true,true);gl.bindVertexArray(null);frustum=oldPlanes;
}

function decodeBase64(s){const raw=atob(s.trim()),out=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)out[i]=raw.charCodeAt(i);return out;}
function prepareNavigation(config){
 navigation=config||{};navReady=false;let grid=navigation.height_grid;
 if(grid?.heights_i16_base64&&grid?.blocked_u8_base64){
  const raw=decodeBase64(grid.heights_i16_base64),view=new DataView(raw.buffer),count=grid.width*grid.depth;
  if(raw.byteLength!==count*2)throw Error('导航高度数据长度与清单不一致。');
  const heights=new Int16Array(count);for(let i=0;i<count;i++)heights[i]=view.getInt16(i*2,true);
  const blocked=decodeBase64(grid.blocked_u8_base64);if(blocked.length!==count)throw Error('导航阻塞数据长度与清单不一致。');
  navigation.grid={...grid,heights,blocked};navReady=navigation.enabled===true;
 }else if(navigation.enabled&&(navigation.ground?.heights||navigation.floors?.length)){navReady=true;}
 tourSamples=navigation.tour?.points||[];
 const start=navigation.start_camera||manifest?.start_camera;
 if(start?.position&&start?.target){walker.position=[...start.position];setWalkLook(start.target);}
 const views=navigation.viewpoints||{};if(views.overview)orbit={...orbit,...views.overview};
 initialWalkPending=navReady;$('walkMode').disabled=!(navReady&&loaded);$('start').disabled=!(navReady&&loaded);$('tour').disabled=!(navReady&&loaded&&tourSamples.length>1);
 text('navScope',navReady?'共享导航骨架 · 地面跟随与导出边界阻挡':'自由观景 · 此资源未提供导航骨架');
}
function polygonContains(x,z,p){let inside=false;for(let i=0,j=p.length-1;i<p.length;j=i++){const a=p[i],b=p[j];if(((a[1]>z)!==(b[1]>z))&&(x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]))inside=!inside;}return inside;}
function floorHeight(x,z){let best=null,priority=-Infinity;for(const f of navigation?.floors||[])if(f.polygon&&polygonContains(x,z,f.polygon)&&(f.priority||0)>=priority){best=f.height;priority=f.priority||0;}return best;}
function sampleGround(x,z){
 if(!navigation)return null;let grid=navigation.grid,override=floorHeight(x,z);
 if(grid){let [ox,oz]=grid.origin,cell=Array.isArray(grid.cell_size)?grid.cell_size:[grid.cell_size,grid.cell_size],gx=(x-ox)/cell[0],gz=(z-oz)/cell[1];
  let nearestX=Math.round(gx),nearestZ=Math.round(gz);if(nearestX<0||nearestZ<0||nearestX>=grid.width||nearestZ>=grid.depth)return null;
  // Exported mask already includes the character radius. Do not dilate again.
  if(grid.blocked[nearestZ*grid.width+nearestX])return null;
  let ix=Math.floor(gx),iz=Math.floor(gz);if(ix<0||iz<0||ix+1>=grid.width||iz+1>=grid.depth)return null;
  let ids=[iz*grid.width+ix,iz*grid.width+ix+1,(iz+1)*grid.width+ix,(iz+1)*grid.width+ix+1],values=ids.map(i=>grid.heights[i]);
  if(values.some(v=>v===(grid.invalid_height??-32768)))return null;
  if(override!==null)return override;
  let fx=gx-ix,fz=gz-iz;return lerp(lerp(values[0],values[1],fx),lerp(values[2],values[3],fx),fz)*(grid.height_scale??.01);
 }
 if(override!==null)return override;let g=navigation.ground;if(!g?.heights)return null;
 let cell=Array.isArray(g.cell_size)?g.cell_size:[g.cell_size,g.cell_size],gx=(x-g.origin[0])/cell[0],gz=(z-g.origin[1])/cell[1],ix=Math.floor(gx),iz=Math.floor(gz);
 if(ix<0||iz<0||ix+1>=g.width||iz+1>=g.depth)return g.default_height??null;
 let v=[g.heights[iz*g.width+ix],g.heights[iz*g.width+ix+1],g.heights[(iz+1)*g.width+ix],g.heights[(iz+1)*g.width+ix+1]];if(v.some(a=>!Number.isFinite(a)))return null;
 return lerp(lerp(v[0],v[1],gx-ix),lerp(v[2],v[3],gx-ix),gz-iz);
}
function barrierAt(x,z,foot){
 const r=navigation.radius??.26,top=foot+(navigation.body_height??1.8);
 for(const c of navigation.colliders||[]){
  const minY=c.min_y??c.min?.[1]??((c.center?.[1]||0)-(c.half_extents?.[1]||0)),maxY=c.max_y??c.max?.[1]??((c.center?.[1]||0)+(c.half_extents?.[1]||0));
  if(top<=minY+.02||foot+.04>=maxY)continue;
  if(c.type==='cylinder'){if(Math.hypot(x-c.center[0],z-c.center[2])<(c.radius+r))return true;}
  else if(c.type==='segment'){let dx=c.b[0]-c.a[0],dz=c.b[1]-c.a[1],t=clamp(((x-c.a[0])*dx+(z-c.a[1])*dz)/(dx*dx+dz*dz||1),0,1);if(Math.hypot(x-c.a[0]-t*dx,z-c.a[1]-t*dz)<r+(c.thickness||0)/2)return true;}
  else {let px=x,pz=z,lo=c.min,hi=c.max;if(c.type==='obb'){let a=-(c.yaw||0),dx=x-c.center[0],dz=z-c.center[2];px=Math.cos(a)*dx-Math.sin(a)*dz;pz=Math.sin(a)*dx+Math.cos(a)*dz;lo=c.half_extents.map(v=>-v);hi=c.half_extents;}if(lo&&hi&&Math.hypot(px-clamp(px,lo[0],hi[0]),pz-clamp(pz,lo[2],hi[2]))<r)return true;}
 }return false;
}
function candidateMove(position,x,z){
 const ground=sampleGround(x,z);if(ground===null||!Number.isFinite(ground))return null;const eyeHeight=navigation.eye_height??1.6,foot=position[1]-eyeHeight;
 if(ground-foot>(navigation.step_height??.30)+.015||foot-ground>.8)return null;
 if(navigation.world_bounds&&!insideBounds([x,ground,z],navigation.world_bounds))return null;
 if(barrierAt(x,z,ground))return null;
 const next=[x,ground+eyeHeight,z],room=navigation.interior;
 if(room?.bounds&&insideBounds(next,room.bounds)&&zones.get('interior')?.status!=='loaded'){
  requestZone('interior',true);movementNotice='室内正在载入，请在入口稍候';return null;
 }
 movementNotice='';return next;
}
function moveWalker(dx,dz){
 const length=Math.hypot(dx,dz),steps=Math.max(1,Math.ceil(length/.06));dx/=steps;dz/=steps;
 for(let s=0;s<steps;s++){let p=walker.position,n=candidateMove(p,p[0]+dx,p[2]+dz);
  if(!n)n=candidateMove(p,p[0]+dx,p[2]);if(!n)n=candidateMove(p,p[0],p[2]+dz);if(n)walker.position=n;
 }
}
function setWalkLook(target){let d=norm(sub(target,walker.position));walker.yaw=Math.atan2(-d[0],-d[2]);walker.pitch=Math.asin(clamp(d[1],-.99,.99));}
function stopInput(){keys.clear();joystick.x=joystick.y=0;joystick.id=null;pointers.clear();lookDragging=false;$('stickKnob').style.transform='translate(-50%,-50%)';}
function setMode(next){if(next==='walk'&&(!navReady||!loaded))return;initialWalkPending=false;mode=next;tourPlaying=false;autoOrbit=false;cameraMove=null;stopInput();
 $('orbitMode').setAttribute('aria-pressed',String(mode==='orbit'));$('walkMode').setAttribute('aria-pressed',String(mode==='walk'));$('tour').setAttribute('aria-pressed','false');
 document.body.dataset.mode=mode;text('modeHint',mode==='walk'?(coarse?'左侧移动 · 右侧拖动转头':'点击画面转头 · WASD 行走 · Esc 释放鼠标'):'拖动环绕 · 双指缩放／平移');
 if(mode==='orbit'&&document.pointerLockElement===canvas)document.exitPointerLock();interactedAt=performance.now();
}
function startWalk(){if(!navReady||!loaded)return;const s=navigation.start_camera||manifest.start_camera;if(s){walker.position=[...s.position];setWalkLook(s.target);}setMode('walk');}
function chooseView(id){let defaults={overview:{target:[0,16,0],distance:78,yaw:0,pitch:.2},entry:{target:[0,2,5],distance:12,yaw:0,pitch:.05},courtyard:{target:[-4,1.5,14],distance:13,yaw:-.6,pitch:.18}};
 const to={...defaults[id],...(navigation?.viewpoints?.[id]||{})};setMode('orbit');cameraMove={start:performance.now(),from:{...orbit,target:[...orbit.target]},to};}
function playTour(){if(!navReady||tourSamples.length<2)return;if(tourPlaying){stopTour();return;}setMode('walk');tourTime=0;tourPlaying=true;$('tour').setAttribute('aria-pressed','true');text('tour','停止漫游');}
function updateCamera(now,dt){
 if(tourPlaying){tourTime+=dt;let end=navigation.tour.duration_seconds??tourSamples[tourSamples.length-1].t;if(tourTime>=end){tourTime=end;tourPlaying=false;text('tour','预设漫游');$('tour').setAttribute('aria-pressed','false');}
  let b=tourSamples.findIndex(p=>p.t>=tourTime);if(b<0)b=tourSamples.length-1;else if(b<1)b=1;let a=tourSamples[b-1],c=tourSamples[b],t=clamp((tourTime-a.t)/(c.t-a.t||1),0,1),pos=a.position.map((v,i)=>lerp(v,c.position[i],t));
  if(navigation.interior?.bounds&&insideBounds(pos,navigation.interior.bounds)&&zones.get('interior')?.status!=='loaded'){requestZone('interior',true);tourTime=Math.max(0,tourTime-dt);movementNotice='预设漫游等待室内载入';}
  else{walker.position=pos;setWalkLook(a.target.map((v,i)=>lerp(v,c.target[i],t)));movementNotice='';}
 }else if(mode==='walk'&&navReady&&loaded){
  let forward=(keys.has('KeyW')||keys.has('ArrowUp')?1:0)-(keys.has('KeyS')||keys.has('ArrowDown')?1:0)-joystick.y;
  let side=(keys.has('KeyD')?1:0)-(keys.has('KeyA')?1:0)+joystick.x,l=Math.hypot(forward,side);if(l>1){forward/=l;side/=l;}
  if(l){let speed=(navigation.walk_speed??2.2)*(keys.has('ShiftLeft')?(navigation.run_multiplier??1.45):1);moveWalker((Math.cos(walker.yaw)*side-Math.sin(walker.yaw)*forward)*speed*dt,(-Math.sin(walker.yaw)*side-Math.cos(walker.yaw)*forward)*speed*dt);interactedAt=now;}
  if(keys.has('ArrowLeft'))walker.yaw+=dt*.9;if(keys.has('ArrowRight'))walker.yaw-=dt*.9;
 }
 if(mode==='orbit'){if(cameraMove){let t=clamp((now-cameraMove.start)/800,0,1),s=t*t*(3-2*t),a=cameraMove.from,b=cameraMove.to;orbit.target=a.target.map((v,i)=>lerp(v,b.target[i],s));for(let k of ['distance','yaw','pitch'])orbit[k]=lerp(a[k],b[k],s);if(t===1)cameraMove=null;}else if(autoOrbit&&!pointers.size){orbit.yaw+=dt*.09;interactedAt=now;}}
}
function cameraPose(){if(mode==='walk'){let f=[-Math.sin(walker.yaw)*Math.cos(walker.pitch),Math.sin(walker.pitch),-Math.cos(walker.yaw)*Math.cos(walker.pitch)];return {eye:walker.position,forward:f,to:walker.position.map((v,i)=>v+f[i])};}
 const t=orbit.target,d=orbit.distance,e=[t[0]+Math.sin(orbit.yaw)*Math.cos(orbit.pitch)*d,t[1]+Math.sin(orbit.pitch)*d,t[2]+Math.cos(orbit.yaw)*Math.cos(orbit.pitch)*d];return {eye:e,forward:norm(sub(t,e)),to:t};}
function portalVisible(eye){const room=navigation?.interior;if(room?.occlusion_enabled!==true||!room?.bounds||insideBounds(eye,room.bounds,.4)||!room.portals?.length)return true;
 return room.portals.some(p=>{let radius=Math.hypot(p.width/2,p.height/2);return distance3(eye,p.center)<2||sphereVisible(p.center,radius+.8);});}
function portalDistance(eye){let room=navigation?.interior;if(!room)return Infinity;if(insideBounds(eye,room.bounds||{min:[0,0,0],max:[0,0,0]},1))return 0;return room.portals?.length?Math.min(...room.portals.map(p=>distance3(eye,p.center))):distanceBounds(eye,room.bounds);}
function qualityAssets(){return manifest?.qualities?.[quality]?.zones||{};}
function requestZone(id,priority=false){const entry=qualityAssets()[id];if(!entry||manualFile)return;let zone=zones.get(id);
 if(zone?.status==='loaded'){zone.lastWanted=performance.now();return;}
 if(zone?.status==='loading'||zone?.status==='queued')return;if(zone?.status==='error'&&performance.now()-zone.failedAt<10000)return;
 zone={id,entry,status:'queued',lastWanted:performance.now(),controller:new AbortController(),ticket:generation};zones.set(id,zone);if(priority)loadQueue.unshift(zone);else loadQueue.push(zone);pumpQueue();
}
async function zoneBuffer(zone){
 if(OFFLINE){const block=$('skytree-zone-'+quality+'-'+zone.id);if(!block)throw Error('离线 HTML 未包含该实际资源档位。');await yieldFrame();return decodeBase64(block.textContent).buffer;}
 const response=await fetch(zone.entry.url,{cache:'no-store',signal:zone.controller.signal});if(!response.ok)throw Error('分区 '+zone.id+' 下载失败（'+response.status+'）');
 const buffer=await response.arrayBuffer();return buffer;
}
async function pumpQueue(){if(activeLoads||contextLost)return;const zone=loadQueue.shift();if(!zone)return;if(zone.ticket!==generation){pumpQueue();return;}activeLoads++;zone.status='loading';
 try{setZoneProgress(qualitySettings.label+' · 载入 '+({core:'主树与地面',interior:'主室内',courtyard:'庭院',distant:'远景'}[zone.id]||zone.id));
  const buffer=await zoneBuffer(zone);if(zone.ticket!==generation)throw cancelled();const asset=await parseAsset(buffer,zone.id,quality+':'+zone.id,zone.ticket);if(zone.ticket!==generation){dispose(asset.resources);throw cancelled();}
  Object.assign(zone,asset,{status:'loaded',lastWanted:performance.now()});shadowDirty=true;sourceBytes+=asset.bytes;lastLoadError='';
  if(zone.id==='core'){loaded=true;$('loading').hidden=true;$('walkMode').disabled=!navReady;$('start').disabled=!navReady;$('tour').disabled=!(navReady&&tourSamples.length>1);if(initialWalkPending){initialWalkPending=false;startWalk();}requestZone('courtyard');}
 }catch(e){if(!e.aborted&&e.name!=='AbortError'&&zone.ticket===generation){zone.status='error';zone.failedAt=performance.now();lastLoadError=e.message;if(zone.id==='core')showError(e);}}
 finally{activeLoads--;pumpQueue();}
}
function unloadZone(id){let zone=zones.get(id);if(!zone)return;if(zone.controller)zone.controller.abort();if(zone.resources){dispose(zone.resources);sourceBytes-=zone.bytes||0;}zones.delete(id);shadowDirty=true;}
function updateStreaming(now,eye){if(manualFile||!manifest||!loaded||now-lastStream<400)return;lastStream=now;
 const assets=qualityAssets();for(const id of ['courtyard','distant']){const entry=assets[id];if(!entry)continue;let dist=distanceBounds(eye,entry.bounds),want=id==='distant'||mode==='orbit'||dist<qualitySettings.loadDistance;
  if(want)requestZone(id);else{let z=zones.get(id);if(z?.status==='loaded'&&dist>qualitySettings.unloadDistance&&now-z.lastWanted>15000)unloadZone(id);}}
 let pd=portalDistance(eye),room=navigation?.interior,near=pd<(room?.load_distance??18);if(near)requestZone('interior',true);
 else{let z=zones.get('interior');if(z?.status==='loaded'&&pd>(room?.unload_distance??34)&&now-z.lastWanted>12000)unloadZone('interior');}
}
async function chooseQuality(next){if(!QUALITY[next]||!manifest?.qualities?.[next]||(OFFLINE&&next!=='mobile'))return;
 if(perfRecord){perfRecord=null;text('recordPerf','记录10秒表现');text('recordNote','档位变化，本次记录已取消。');}
 stopInput();stopTour();autoOrbit=false;cameraMove=null;$('auto').setAttribute('aria-pressed','false');navReady=!!(navigation?.enabled&&(navigation.grid||navigation.ground?.heights||navigation.floors?.length));$('walkMode').disabled=true;$('start').disabled=true;$('tour').disabled=true;
 quality=next;qualitySettings={...QUALITY[next],maxPixels:manifest.qualities[next].pixel_cap||QUALITY[next].maxPixels};generation++;for(const id of [...zones.keys()])unloadZone(id);loadQueue=[];loaded=false;manualFile=null;sourceBytes=0;adaptiveScale=1;fpsStart=0;frameEMA=16;resetShadow();
 for(const b of document.querySelectorAll('[data-quality]'))b.setAttribute('aria-pressed',String(b.dataset.quality===quality));
 const completeGLB=manifest.qualities[next].complete_glb||manifest.qualities[next].model_url;$('qualityFile').hidden=OFFLINE||!completeGLB;if(completeGLB&&!OFFLINE){$('qualityFile').href=completeGLB;$('qualityFile').textContent='下载当前 '+qualitySettings.label+' 完整 GLB';}
 text('actualQuality',qualitySettings.label+(OFFLINE?' · 离线手机资源':''));$('loading').hidden=false;text('loadtitle','正在载入 '+qualitySettings.label);requestZone('core',true);
}
function updateGolden(now){
 if(!goldAnimation)return;const t=clamp((now-goldAnimation.start)/goldAnimation.duration,0,1),e=t*t*(3-2*t);goldMix=lerp(goldAnimation.from,goldAnimation.to,e);if(t===1){goldMix=goldTarget;goldAnimation=null;}
}
function toggleGolden(){
 goldTarget=goldTarget?0:1;const now=performance.now();goldAnimation=reducedMotion?null:{start:now,duration:3000,from:goldMix,to:goldTarget};if(reducedMotion)goldMix=goldTarget;interactedAt=now;
 $('golden').setAttribute('aria-pressed',String(!!goldTarget));text('golden',goldTarget?'金黄树冠 · 开':'金黄树冠');text('goldenScope',goldTarget?'主树全冠金黄渐变 · 周边暖光为网页近似':'原色基准 · 金黄状态可切换；完整天气仍在 Blender');
}
function drawModel(eye,vp){
 gl.useProgram(program);gl.uniformMatrix4fv(U.shadowVP,false,shadowVP);gl.uniform1i(U.shadowEnabled,!!shadowTexture);gl.uniform1f(U.shadowTexel,1/Math.max(1,shadowSize));gl.uniform1i(U.shadowTex,1);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,shadowTexture);gl.useProgram(program);gl.uniformMatrix4fv(U.vp,false,vp);gl.uniform3fv(U.eye,eye);gl.uniform1i(U.tex,0);gl.uniform1f(U.fogDensity,qualitySettings.fog);
 gl.uniform1f(U.goldMix,goldMix);const crown=manifest?.qualities?.[quality]?.golden_crown_volume||{center:[0,23,0],radius:22};gl.uniform4fv(U.goldenCrown,[...crown.center,crown.radius]);
 const lights=(manifest?.runtime_lighting?.lights||[]).slice(0,({mobile:1,standard:2,high:4,ultra:4})[quality]);const lp=new Float32Array(16),lc=new Float32Array(12);lights.forEach((l,i)=>{lp.set([...l.position,l.intensity],i*4);lc.set(l.color,i*3)});gl.uniform4fv(U['roomLights[0]'],lp);gl.uniform3fv(U['roomLightColors[0]'],lc);gl.uniform1i(U.roomLightCount,manualFile?0:lights.length);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LESS);gl.depthMask(true);gl.disable(gl.BLEND);
 let opaque=[],transparent=[],roomVisible=portalVisible(eye);
 for(const zone of zones.values()){if(zone.status!=='loaded')continue;if(zone.id==='interior'&&!roomVisible){culledBatches+=zone.draws.length;continue;}
  for(const d of zone.draws){let maxDistance=zone.id==='courtyard'?qualitySettings.propDistance:qualitySettings.distance;
   if(!sphereVisible(d.center,d.radius)||(zone.id!=='core'&&distance3(eye,d.center)-d.radius>maxDistance)){culledBatches++;continue;}
   (d.blend?transparent:opaque).push(d);
  }
 }
 opaque.sort((a,b)=>a.materialKey.localeCompare(b.materialKey));transparent.sort((a,b)=>distance3(eye,b.center)-distance3(eye,a.center));
 let lastMaterial=null,lastNormals=null;
 for(const list of [opaque,transparent]){if(list===transparent){gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);}
  for(const d of list){gl.bindVertexArray(d.vao);if(d.materialKey!==lastMaterial){gl.uniform4fv(U.color,d.color);gl.uniform3fv(U.emission,d.emission);gl.uniform1f(U.alphaCut,d.cut);gl.uniform1i(U.hasTex,!!d.texture);gl.uniform1f(U.roughness,d.roughness);gl.uniform1f(U.metallic,d.metallic);gl.uniform1i(U.groundMaterial,!!d.groundMaterial);gl.uniform1i(U.surfaceCode,d.surfaceCode||0);gl.uniform1i(U.localRoomSurface,!!d.localRoomSurface);gl.uniform1i(U.mainTreeLeaf,!!d.mainTreeLeaf);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,d.texture);lastMaterial=d.materialKey;}
   if(d.hasNormals!==lastNormals){gl.uniform1i(U.hasNormal,d.hasNormals);lastNormals=d.hasNormals;}if(d.indexType!==null)gl.drawElementsInstanced(d.mode,d.count,d.indexType,d.indexOffset,d.instanceCount);else gl.drawArraysInstanced(d.mode,0,d.count,d.instanceCount);frameDrawcalls++;frameTriangles+=d.triangles;
  }
 }
 gl.depthMask(true);gl.disable(gl.BLEND);gl.bindVertexArray(null);
}
function render(now){
 requestAnimationFrame(render);if(!gl||contextLost||!visible){lastTime=0;return;}let dt=lastTime?Math.min((now-lastTime)/1000,.05):0;lastTime=now;updateCamera(now,dt);const wasGoldAnimating=!!goldAnimation;updateGolden(now);
 const moving=wasGoldAnimating||tourPlaying||cameraMove||autoOrbit||keys.size||pointers.size||now-interactedAt<1800;
 if(!moving&&!activeLoads&&!shadowDirty&&now-lastRender<250)return;lastRender=now;
 const pose=cameraPose();lastEye=pose.eye;lastForward=pose.forward;let w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio||1,qualitySettings.dpr);
 let scale=Math.min(dpr,Math.sqrt(qualitySettings.maxPixels/(Math.max(1,w*h))))*adaptiveScale;
 w=Math.max(1,Math.min(maxCanvasSize,Math.round(w*scale)));h=Math.max(1,Math.min(maxCanvasSize,Math.round(h*scale)));
 if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h);}
 frameDrawcalls=0;frameTriangles=0;culledBatches=0;if(loaded)renderShadow(pose.eye);gl.viewport(0,0,w,h);gl.clearColor(.7,.81,.74,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.depthMask(false);
 gl.useProgram(skyProgram);gl.bindVertexArray(skyVao);let right=norm(cross(pose.forward,[0,1,0])),up=cross(right,pose.forward),hfov=(mode==='orbit'?58:65)*Math.PI/360;
 gl.uniform3fv(S.forward,pose.forward);gl.uniform3fv(S.right,right);gl.uniform3fv(S.up,up);gl.uniform2f(S.fovScale,Math.tan(hfov),Math.tan(hfov)/(w/h));gl.drawArrays(gl.TRIANGLES,0,3);frameDrawcalls++;
 lastVP=mul(perspective(w/h),viewMatrix(pose.eye,pose.to));updateFrustum(lastVP);if(loaded)drawModel(pose.eye,lastVP);else gl.depthMask(true);updateStreaming(now,pose.eye);
 if(!fpsStart){fpsStart=now;fpsFrames=0;}else fpsFrames++;if(now-fpsStart>=1000){displayFps=fpsFrames*1000/(now-fpsStart);fpsFrames=0;fpsStart=now;
  if(moving&&loaded&&now-adaptTime>2500){if(displayFps<26&&adaptiveScale>.58)adaptiveScale=Math.max(.58,adaptiveScale*.88);else if(displayFps>53&&adaptiveScale<1)adaptiveScale=Math.min(1,adaptiveScale+.04);adaptTime=now;}}
 recordRenderedFrame(now,w,h);if(now-lastHud>500){lastHud=now;updateHUD(w,h,moving);}
}
function updateHUD(w,h,moving){
 text('fps',loaded?(moving&&displayFps?displayFps.toFixed(0):'空闲'):'—');text('drawcalls',frameDrawcalls.toLocaleString());text('triangles',frameTriangles.toLocaleString());text('culled',culledBatches.toLocaleString());text('resolution',w+' × '+h);
 const ready=[...zones.values()].filter(z=>z.status==='loaded'),total=ready.reduce((n,z)=>n+(z.triangles||0),0),gpu=ready.reduce((n,z)=>n+(z.resources?.gpuBytes||0),0);
 text('loadedZones',ready.length+'/'+(manualFile?1:4));text('sourcePrimitives',ready.reduce((n,z)=>n+(z.sourceCount||0),0).toLocaleString());text('preparedBatches',ready.reduce((n,z)=>n+z.draws.length,0).toLocaleString());const textureBytes=[...texturePool.values()].reduce((n,t)=>n+t.gpuBytes,0);text('loadedBudget',(total/1000).toFixed(0)+'k 三角形 · '+(gpu/1048576).toFixed(1)+' MiB 幾何 · '+(textureBytes/1048576).toFixed(1)+' MiB 共用紋理估計');
 text('renderState',moving?'实时交互':'空闲节能绘制');text('shadowState',shadowTexture?'方向光影图 '+shadowSize+'²':'顶点明暗 + 树冠地面近似');text('status',movementNotice||lastLoadError||(activeLoads?zoneMessage:(OFFLINE?'离线手机档 · 分区按需解码':'实际 '+qualitySettings.label+' 资源 · V5 葉型與電視室內')));
 for(const id of ['core','interior','courtyard','distant']){const el=$('zone-'+id),status=zones.get(id)?.status||'idle';if(el){el.dataset.state=status;el.title=({loaded:'已载入',loading:'正在载入',queued:'等待载入',idle:'尚未需要',error:'载入失败，可重试'}[status]);}}
}

function startPerformanceRecord(){
 if(!loaded){text('recordNote','请等主树载入后再记录。');return;}
 if(perfRecord)return;
 if(perfDownloadURL){URL.revokeObjectURL(perfDownloadURL);perfDownloadURL=null;}$('recordDownload').hidden=true;
 perfRecord={started_utc:new Date().toISOString(),quality,mode,frames:[],elapsed:0,last:null,canvas:[],first_canvas:[canvas.width,canvas.height]};
 text('recordPerf','正在记录 10 秒');text('recordNote','请按平常方式操作。静止时约4FPS是主动省电绘制，不表示设备失败。切出页面时间不计入；切换画质会取消本次记录。');
}
function recordRenderedFrame(now,w,h){
 if(!perfRecord||!loaded||!visible)return;const r=perfRecord;if(r.last!==null){let elapsed=now-r.last;if(elapsed>0){r.frames.push(elapsed);r.elapsed+=elapsed;}}r.last=now;
 if(!r.canvas.some(v=>v[0]===w&&v[1]===h))r.canvas.push([w,h]);
 text('recordPerf','记录中 '+Math.min(10,r.elapsed/1000).toFixed(1)+' / 10 秒');if(r.elapsed<10000)return;
 const sorted=[...r.frames].sort((a,b)=>a-b),quantile=p=>{let k=(sorted.length-1)*p,a=Math.floor(k),b=Math.ceil(k);return lerp(sorted[a],sorted[b],k-a);};
 const ready=[...zones.values()].filter(z=>z.status==='loaded');
 const report={schema:'skytree.browser.performance.v1',runtime_version:'V7',golden_crown_mix:goldMix,started_utc:r.started_utc,completed_utc:new Date().toISOString(),quality:r.quality,mode:r.mode,
  measured_visible_seconds:r.elapsed/1000,rendered_intervals:r.frames.length,actual_draw_fps:r.frames.length*1000/r.elapsed,
  frame_ms:{p50:quantile(.5),p95:quantile(.95),min:sorted[0],max:sorted[sorted.length-1]},canvas_sizes:r.canvas,viewport_css:[canvas.clientWidth,canvas.clientHeight],
  loaded_glb_bytes:ready.reduce((n,z)=>n+(z.bytes||0),0),loaded_geometry_buffer_bytes:ready.reduce((n,z)=>n+(z.resources?.gpuBytes||0),0),shared_texture_gpu_estimate_bytes:[...texturePool.values()].reduce((n,t)=>n+t.gpuBytes,0),
  loaded_zones:ready.map(z=>({zone:z.id,glb_bytes:z.bytes,triangles:z.triangles,source_primitives_before_viewer_batching:z.sourceCount,prepared_batches:z.draws.length})),
  shadow_map_size:shadowSize,adaptive_pixel_scale:adaptiveScale,offline:OFFLINE,hidden_time_excluded:true,idle_render_interval_ms:250,idle_policy:'Approximately 4 FPS while inactive is intentional power saving, not device failure.',
  scope:'User-triggered measurement in this browser and view. Includes actual rendering and streaming stalls while visible; idle rendering is intentionally reduced. Not a guarantee for other devices or scenes.'};
 const blob=new Blob([JSON.stringify(report,null,2)],{type:'application/json'});perfDownloadURL=URL.createObjectURL(blob);$('recordDownload').href=perfDownloadURL;$('recordDownload').download='SkyTree_V7_'+r.quality+'_Performance.json';$('recordDownload').hidden=false;
 text('recordPerf','重新记录10秒');text('recordNote','记录已完成，可下载本设备的实际表现 JSON。');perfRecord=null;
}

function showError(e){if(e?.aborted)return;$('loading').hidden=false;$('loading').classList.add('ready');text('loadtitle','资源暂未载入');text('loadtext',e.message||String(e));text('status','可重试载入；手动打开 GLB 时使用自由观景模式。');}
async function openFile(file){if(!file)return;generation++;for(const id of [...zones.keys()])unloadZone(id);loadQueue=[];manualFile=file;loaded=false;setMode('orbit');navReady=false;$('walkMode').disabled=true;$('tour').disabled=true;
 $('loading').hidden=false;text('loadtitle','正在打开 '+file.name);text('actualQuality','本地文件 · 自由观景');try{let asset=await parseAsset(await file.arrayBuffer(),file.name,'local',generation);zones.set('core',{...asset,status:'loaded',id:'core'});loaded=true;$('loading').hidden=true;}catch(e){showError(e);}}
function stopTour(){tourPlaying=false;text('tour','预设漫游');$('tour').setAttribute('aria-pressed','false');}
function look(dx,dy){stopTour();walker.yaw-=dx*.003;walker.pitch=clamp(walker.pitch-dy*.003,-1.30,1.30);interactedAt=performance.now();}
function pointerDown(e){if(e.target!==canvas)return;canvas.focus({preventScroll:true});interactedAt=performance.now();cameraMove=null;
 if(mode==='walk'&&e.pointerType==='mouse'){canvas.requestPointerLock?.();lookDragging=true;}
 pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,pan:e.shiftKey||e.button===2,type:e.pointerType});canvas.setPointerCapture(e.pointerId);
}
function pointerMove(e){const p=pointers.get(e.pointerId);if(inputLocked&&e.pointerType==='mouse'&&mode==='walk'){look(e.movementX,e.movementY);return;}if(!p)return;
 const dx=e.clientX-p.x,dy=e.clientY-p.y;interactedAt=performance.now();
 if(mode==='walk'){look(dx,dy);p.x=e.clientX;p.y=e.clientY;return;}
 if(pointers.size>=2){const pair=[...pointers.entries()].slice(0,2),other=pair.find(a=>a[0]!==e.pointerId)?.[1];if(other){let before=Math.hypot(p.x-other.x,p.y-other.y),after=Math.hypot(e.clientX-other.x,e.clientY-other.y);if(before>4&&after>4)orbit.distance=clamp(orbit.distance*before/after,1.5,280);orbit.target[0]-=dx*orbit.distance*.00035*Math.cos(orbit.yaw);orbit.target[2]+=dx*orbit.distance*.00035*Math.sin(orbit.yaw);orbit.target[1]+=dy*orbit.distance*.00035;}}
 else if(p.pan){orbit.target[0]-=dx*orbit.distance*.0009*Math.cos(orbit.yaw);orbit.target[2]+=dx*orbit.distance*.0009*Math.sin(orbit.yaw);orbit.target[1]+=dy*orbit.distance*.0009;}
 else{orbit.yaw-=dx*.005;orbit.pitch=clamp(orbit.pitch+dy*.005,-1.25,1.43);}p.x=e.clientX;p.y=e.clientY;
}
function pointerEnd(e){pointers.delete(e.pointerId);lookDragging=false;}
function bindInputs(){
 const layout=()=>document.documentElement.style.setProperty('--toolbar-bottom',document.querySelector('.top').getBoundingClientRect().bottom+8+'px');new ResizeObserver(layout).observe(document.querySelector('.top'));layout();
 canvas.addEventListener('pointerdown',pointerDown);canvas.addEventListener('pointermove',pointerMove);canvas.addEventListener('pointerup',pointerEnd);canvas.addEventListener('pointercancel',pointerEnd);canvas.addEventListener('contextmenu',e=>e.preventDefault());
 canvas.addEventListener('wheel',e=>{if(mode!=='orbit')return;e.preventDefault();orbit.distance=clamp(orbit.distance*Math.exp(e.deltaY*.001),1.5,280);interactedAt=performance.now();},{passive:false});
 document.addEventListener('pointerlockchange',()=>{inputLocked=document.pointerLockElement===canvas;if(!inputLocked)stopInput();});
 document.addEventListener('keydown',e=>{if(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','ShiftLeft'].includes(e.code)&&mode==='walk'){e.preventDefault();keys.add(e.code);stopTour();interactedAt=performance.now();}});
 document.addEventListener('keyup',e=>keys.delete(e.code));window.addEventListener('blur',stopInput);
 const stick=$('stick');function stickMove(e){if(joystick.id!==e.pointerId)return;let rect=stick.getBoundingClientRect(),dx=(e.clientX-rect.left-rect.width/2)/(rect.width*.34),dy=(e.clientY-rect.top-rect.height/2)/(rect.height*.34),l=Math.hypot(dx,dy);if(l>1){dx/=l;dy/=l;}joystick.x=Math.abs(dx)<.08?0:dx;joystick.y=Math.abs(dy)<.08?0:dy;$('stickKnob').style.transform='translate(calc(-50% + '+dx*34+'px),calc(-50% + '+dy*34+'px))';stopTour();interactedAt=performance.now();}
 stick.addEventListener('pointerdown',e=>{e.preventDefault();joystick.id=e.pointerId;stick.setPointerCapture(e.pointerId);stickMove(e);});stick.addEventListener('pointermove',stickMove);for(let kind of ['pointerup','pointercancel','lostpointercapture'])stick.addEventListener(kind,()=>{joystick.id=null;joystick.x=joystick.y=0;$('stickKnob').style.transform='translate(-50%,-50%)';});
 $('orbitMode').onclick=()=>setMode('orbit');$('walkMode').onclick=()=>setMode('walk');$('start').onclick=startWalk;$('tour').onclick=playTour;
 for(const id of ['overview','entry','courtyard'])$(id).onclick=()=>chooseView(id);
 $('auto').onclick=()=>{if(mode!=='orbit')setMode('orbit');autoOrbit=!autoOrbit;$('auto').setAttribute('aria-pressed',String(autoOrbit));};
 for(const button of document.querySelectorAll('[data-quality]'))button.onclick=()=>chooseQuality(button.dataset.quality);
 $('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}catch(e){text('status','当前嵌入方式未开放全屏；可在独立查看器页面打开。');}};
 $('recordPerf').onclick=startPerformanceRecord;$('golden').onclick=toggleGolden;
 $('detailsToggle').onclick=()=>{const panel=$('performance');panel.hidden=!panel.hidden;$('detailsToggle').setAttribute('aria-expanded',String(!panel.hidden));};
 $('retry').onclick=()=>{lastLoadError='';for(const [id,z] of zones)if(z.status==='error')zones.delete(id);requestZone('core',true);if(loaded)updateStreaming(performance.now()+500,lastEye);};
 $('file').onchange=e=>openFile(e.target.files[0]);canvas.addEventListener('dragover',e=>e.preventDefault());canvas.addEventListener('drop',e=>{e.preventDefault();openFile(e.dataTransfer?.files[0]);});
 document.addEventListener('visibilitychange',()=>{visible=!document.hidden;fpsStart=0;lastTime=0;if(perfRecord)perfRecord.last=null;if(!visible)stopInput();});
 canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();contextLost=true;const order=['mobile','standard','high','ultra'];restoreQuality=OFFLINE?'mobile':order[Math.max(0,order.indexOf(quality)-1)];if(perfRecord){perfRecord=null;text('recordPerf','记录10秒表现');text('recordNote','图形上下文中断，本次记录已取消。');}generation++;loaded=false;for(const z of zones.values())z.controller?.abort();loadQueue=[];showError(Error('图形上下文中断，浏览器恢复后会重新按区载入。'));});
 canvas.addEventListener('webglcontextrestored',()=>{contextLost=false;zones.clear();texturePool.clear();sourceBytes=0;shadowFBO=shadowTexture=null;try{initGL();if(manualFile)openFile(manualFile);else chooseQuality(restoreQuality||quality);text('status','图形上下文已恢复；已采用更保守的可用档位重新载入。');}catch(e){showError(e);}});
}
async function boot(){
 try{initGL();bindInputs();requestAnimationFrame(render);
  if(OFFLINE){manifest=JSON.parse($('skytree-manifest').textContent);text('offlineNote','离线手机档 · 四个真实分区与金黄树冠开关；高档请启动完整本地站点。');}
  else{if(location.protocol==='file:')throw Error('此模板需通过本地服务器打开；可双击随包的 SkyTree_Local_Viewer.html。');const response=await fetch('/runtime/runtime_manifest.json',{cache:'no-store'});if(!response.ok)throw Error('V7 运行清单尚未载入。');manifest=await response.json();}
  if(manifest.version!=='V7'||manifest.up_axis!=='Y'||manifest.units!=='meters')throw Error('运行清单需要 V7 / Y-up / meters。');
  prepareNavigation(manifest.navigation);for(const b of document.querySelectorAll('[data-quality]')){b.disabled=!manifest.qualities?.[b.dataset.quality]||(OFFLINE&&b.dataset.quality!=='mobile');if(b.disabled)b.title=OFFLINE?'离线单文件只包含真实手机档；完整本地站点提供其他档位。':'该档位未提供实际资源。';}
  if(!manifest.qualities?.[quality])quality=Object.keys(manifest.qualities||{}).find(k=>QUALITY[k]);if(!quality)throw Error('清单没有实际模型档位。');
  await chooseQuality(quality);if(!navReady)setMode('orbit');
 }catch(e){showError(e);}
}
queueMicrotask(boot);
