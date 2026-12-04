const sizes={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4},widths={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT2:4,MAT3:9,MAT4:16};
function scalar(view,offset,type){switch(type){case 5120:return view.getInt8(offset);case 5121:return view.getUint8(offset);case 5122:return view.getInt16(offset,true);case 5123:return view.getUint16(offset,true);case 5125:return view.getUint32(offset,true);case 5126:return view.getFloat32(offset,true);default:throw Error('GLB 使用了不支持的数值类型。')}}
function normalized(v,type){switch(type){case 5120:return Math.max(v/127,-1);case 5121:return v/255;case 5122:return Math.max(v/32767,-1);case 5123:return v/65535;default:return v}}
async function parseAsset(buffer,name,assetKey,ticket){
  if(!gl||contextLost)throw Error('WebGL 2 暂不可用，请恢复浏览器图形功能后重试。');
  const resources={buffers:[],vaos:[],textures:[],textureKeys:[],gpuBytes:0};
  try{
    const dv=new DataView(buffer);if(buffer.byteLength<20||dv.getUint32(0,true)!==0x46546c67)throw Error('所选文件不是有效的 GLB 容器。');
    if(dv.getUint32(4,true)!==2)throw Error('查看器支持 glTF 2.0 GLB。');
    const declared=dv.getUint32(8,true);if(declared>buffer.byteLength)throw Error('GLB 数据不完整，请重新下载完整文件。');
    let off=12,gltf,bin;
    while(off+8<=declared){let len=dv.getUint32(off,true),type=dv.getUint32(off+4,true);if(off+8+len>declared)throw Error('GLB 数据块超出文件范围。');if(type===0x4e4f534a)gltf=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,off+8,len)).replace(/\0+$/,''));if(type===0x004e4942)bin=new Uint8Array(buffer,off+8,len);off+=8+len;}
    if(!gltf||!bin)throw Error('GLB 缺少模型数据。');
    if((gltf.extensionsRequired||[]).some(x=>x==='KHR_draco_mesh_compression'||x==='EXT_meshopt_compression'))throw Error('此轻量查看器不解码 Draco／Meshopt；请选择随包的未压缩基础 GLB。');
    const views=gltf.bufferViews||[],accessors=gltf.accessors||[],viewGPU=new Map(),denseCache=new Map(),binaryView=new DataView(bin.buffer,bin.byteOffset,bin.byteLength);
    function viewInfo(i){const v=views[i];if(!v||v.buffer&&v.buffer!==0)throw Error('此查看器需要 GLB 内嵌的模型缓冲区。');if((v.byteOffset||0)+v.byteLength>bin.byteLength)throw Error('模型缓冲区不完整。');return v;}
    function bufferGPU(i,target=gl.ARRAY_BUFFER){const key=i+':'+target;if(viewGPU.has(key))return viewGPU.get(key);let v=viewInfo(i),b=gl.createBuffer();resources.buffers.push(b);gl.bindBuffer(target,b);gl.bufferData(target,bin.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength),gl.STATIC_DRAW);resources.gpuBytes+=v.byteLength;viewGPU.set(key,b);return b;}
    function denseAccessor(ai){
      if(denseCache.has(ai))return denseCache.get(ai);
      let a=accessors[ai];if(!a)throw Error('模型引用了缺失的几何数据。');let components=widths[a.type],bytes=sizes[a.componentType];if(!components||!bytes)throw Error('模型访问器类型不受支持。');
      let data=new Float32Array(a.count*components);
      if(a.bufferView!==undefined){let v=viewInfo(a.bufferView),stride=v.byteStride||components*bytes,start=(v.byteOffset||0)+(a.byteOffset||0);for(let i=0;i<a.count;i++)for(let ch=0;ch<components;ch++){let value=scalar(binaryView,start+i*stride+ch*bytes,a.componentType);data[i*components+ch]=a.normalized?normalized(value,a.componentType):value;}}
      if(a.sparse){let sp=a.sparse,iv=viewInfo(sp.indices.bufferView),vv=viewInfo(sp.values.bufferView),istart=(iv.byteOffset||0)+(sp.indices.byteOffset||0),vstart=(vv.byteOffset||0)+(sp.values.byteOffset||0),ib=sizes[sp.indices.componentType];for(let i=0;i<sp.count;i++){let index=scalar(binaryView,istart+i*ib,sp.indices.componentType);for(let ch=0;ch<components;ch++){let val=scalar(binaryView,vstart+(i*components+ch)*bytes,a.componentType);data[index*components+ch]=a.normalized?normalized(val,a.componentType):val;}}}
      denseCache.set(ai,data);return data;
    }
    let textures=[];
    for(const tx of gltf.textures||[]){
      const im=gltf.images?.[tx.source];if(!im||im.bufferView===undefined){textures.push(null);continue;}
      let v=viewInfo(im.bufferView),bytes=bin.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength);
      try{
        const hash=globalThis.crypto?.subtle?await crypto.subtle.digest('SHA-256',bytes):null;
        const samplerKey=JSON.stringify(gltf.samplers?.[tx.sampler]||{});const key=(hash?[...new Uint8Array(hash)].map(v=>v.toString(16).padStart(2,'0')).join(''):assetKey+':texture:'+tx.source)+'|'+samplerKey;
        if(ticket!==generation)throw cancelled();
        let cached=texturePool.get(key);
        if(!cached){
          const bitmap=await createImageBitmap(new Blob([bytes],{type:im.mimeType||'image/png'}),{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'none'});
          if(ticket!==generation){bitmap.close();throw cancelled();}
          // An independent zone may have completed this same texture while
          // ImageBitmap decoded. Reuse the exact content-addressed GPU image.
          cached=texturePool.get(key);
          if(!cached){
            const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.SRGB8_ALPHA8,gl.RGBA,gl.UNSIGNED_BYTE,bitmap);gl.generateMipmap(gl.TEXTURE_2D);
            const sampler=gltf.samplers?.[tx.sampler]||{};gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,sampler.wrapS||gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,sampler.wrapT||gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,sampler.minFilter||gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,sampler.magFilter||gl.LINEAR);
            cached={texture:t,references:0,gpuBytes:Math.ceil(bitmap.width*bitmap.height*4*4/3)};texturePool.set(key,cached);
          }
          bitmap.close();
        }
        cached.references++;resources.textureKeys.push(key);textures.push(cached.texture);
      }catch(e){if(e.aborted)throw e;textures.push(null);}

    }
    if(ticket!==generation)throw cancelled();
    const groups=new Map(),materialCache=new Map();let sourceCount=0,triangles=0;
    function material(index){
      if(materialCache.has(index))return materialCache.get(index);
      let m=gltf.materials?.[index]||{},p=m.pbrMetallicRoughness||{},strength=m.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1;
      let out={surfaceCode:m.extras?.surface_code??0,mainTreeLeaf:m.extras?.main_tree_leaf===true,localRoomSurface:name==='interior'||m.extras?.material_family==='plaster',materialKey:assetKey+':'+String(index??-1),color:p.baseColorFactor||[.55,.65,.45,1],emission:(m.emissiveFactor||[0,0,0]).map(x=>x*strength),roughness:p.roughnessFactor??1,metallic:p.metallicFactor??0,texture:p.baseColorTexture?textures[p.baseColorTexture.index]:null,cut:m.alphaMode==='MASK'?(m.alphaCutoff??.5):0,blend:m.alphaMode==='BLEND',groundMaterial:/ground|terrain|soil|path|road|grass_/i.test(m.name||'')};
      materialCache.set(index,out);return out;
    }
    const boundsCache=new Map();
    function primitiveBounds(p,world){
      let ai=p.attributes.POSITION,b=boundsCache.get(ai),a=accessors[ai];
      if(!b){if(a.min&&a.max)b={min:a.min,max:a.max};else{let v=denseAccessor(ai),lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(let i=0;i<v.length;i+=3)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],v[i+k]);hi[k]=Math.max(hi[k],v[i+k]);}b={min:lo,max:hi};}boundsCache.set(ai,b);}
      return transformBounds(b,world);
    }
    function collectPrimitive(p,world){
      if(p.extensions?.KHR_draco_mesh_compression)throw Error('GLB 含 Draco 压缩，请选择未压缩基础导出。');
      if(p.attributes?.POSITION===undefined)return;
      const mat=material(p.material),count=p.indices!==undefined?accessors[p.indices].count:accessors[p.attributes.POSITION].count,mode=p.mode??4;
      const geometryKey=Object.keys(p.attributes).sort().map(k=>k+':'+p.attributes[k]).join(',')+'|'+(p.indices??'-')+'|'+mode;
      // Transparent instances remain individually sortable; the opaque tree,
      // leaves, grass and repeated props are submitted through GPU instancing.
      const bounds=primitiveBounds(p,world),center=boundsCenter(bounds),cell=center.map(v=>Math.floor(v/qualitySettings.cell)).join(',');
      const key=geometryKey+'|m'+mat.materialKey+'|cell'+cell+(mat.blend?'|transparent'+sourceCount:'');
      let group=groups.get(key);if(!group){group={...mat,primitive:p,count,mode,instances:[],cell,bounds:emptyBounds(),hasNormals:p.attributes.NORMAL!==undefined};groups.set(key,group);}
      group.instances.push(world);expandBounds(group.bounds,bounds);sourceCount++;
      if(mode===4)triangles+=Math.floor(count/3);else if(mode===5||mode===6)triangles+=Math.max(0,count-2);
    }
    const active=new Set();
    function visit(index,parent,depth=0){if(depth>512||active.has(index))throw Error('GLB 节点层级无效。');const n=gltf.nodes?.[index];if(!n)return;active.add(index);const world=mul(parent,nodeMatrix(n));if(n.mesh!==undefined){const mesh=gltf.meshes?.[n.mesh];for(const p of mesh?.primitives||[])collectPrimitive(p,world);}for(const child of n.children||[])visit(child,world,depth+1);active.delete(index);}
    const selected=gltf.scenes?.[gltf.scene??0];if(!selected)throw Error('GLB 没有可查看的场景。');for(const root of selected.nodes||[])visit(root,I());
    setZoneProgress(name+' · 正在建立空间批次');
    await new Promise(resolve=>requestAnimationFrame(resolve));if(ticket!==generation)throw cancelled();
    let work=[],singleBuckets=new Map();
    for(const g of groups.values()){
      if(g.instances.length===1&&!g.blend&&g.mode===4&&g.hasNormals){let key=g.materialKey+'|'+g.cell;let bucket=singleBuckets.get(key);if(!bucket){bucket=[];singleBuckets.set(key,bucket);}bucket.push(g);}else work.push(g);
    }
    function mergedBatch(parts){
      if(parts.length===1){work.push(parts[0]);return;}
      let vcount=0,icount=0;for(const g of parts){vcount+=accessors[g.primitive.attributes.POSITION].count;icount+=g.count;}
      const vertices=new Float32Array(vcount*12),indices=new Uint32Array(icount);let vo=0,io=0;
      for(const g of parts){const p=g.primitive,m=g.instances[0],nm=normalMatrix(m),pos=denseAccessor(p.attributes.POSITION),nor=denseAccessor(p.attributes.NORMAL),uv=p.attributes.TEXCOORD_0!==undefined?denseAccessor(p.attributes.TEXCOORD_0):null,colors=p.attributes.COLOR_0!==undefined?denseAccessor(p.attributes.COLOR_0):null,cc=p.attributes.COLOR_0!==undefined?widths[accessors[p.attributes.COLOR_0].type]:4,num=pos.length/3,base=vo;for(let i=0;i<num;i++){const x=pos[i*3],y=pos[i*3+1],z=pos[i*3+2],nx=nor[i*3],ny=nor[i*3+1],nz=nor[i*3+2],k=vo*12;vertices[k]=m[0]*x+m[4]*y+m[8]*z+m[12];vertices[k+1]=m[1]*x+m[5]*y+m[9]*z+m[13];vertices[k+2]=m[2]*x+m[6]*y+m[10]*z+m[14];let ax=nm[0]*nx+nm[3]*ny+nm[6]*nz,ay=nm[1]*nx+nm[4]*ny+nm[7]*nz,az=nm[2]*nx+nm[5]*ny+nm[8]*nz,len=Math.hypot(ax,ay,az)||1;vertices[k+3]=ax/len;vertices[k+4]=ay/len;vertices[k+5]=az/len;vertices[k+6]=uv?uv[i*2]:0;vertices[k+7]=uv?uv[i*2+1]:0;for(let c=0;c<4;c++)vertices[k+8+c]=colors&&c<cc?colors[i*cc+c]:1;vo++;}
        const idx=p.indices!==undefined?denseAccessor(p.indices):null,flip=determinant(m)<0;for(let j=0;j<g.count;j+=3){let a=idx?idx[j]:j,b=idx?idx[j+1]:j+1,c=idx?idx[j+2]:j+2;indices[io++]=base+a;indices[io++]=base+(flip?c:b);indices[io++]=base+(flip?b:c);}}
      const mergedBounds=emptyBounds();for(const part of parts)expandBounds(mergedBounds,part.bounds);
      work.push({...parts[0],bounds:mergedBounds,primitive:null,packedVertices:vertices,packedIndices:indices,count:icount,instances:[I()],hasNormals:true,mergedParts:parts.length});
    }
    for(const parts of singleBuckets.values()){
      let batch=[],vertices=0;for(const g of parts){const n=accessors[g.primitive.attributes.POSITION].count;if(batch.length&&vertices+n>qualitySettings.mergeVertices){mergedBatch(batch);batch=[];vertices=0;}batch.push(g);vertices+=n;}if(batch.length)mergedBatch(batch);
    }
    let finalDraws=[];
    function newBuffer(target,data){let b=gl.createBuffer();resources.buffers.push(b);gl.bindBuffer(target,b);gl.bufferData(target,data,gl.STATIC_DRAW);resources.gpuBytes+=data.byteLength;return b;}
    function bindAttribute(ai,location,components){
      if(ai===undefined){gl.disableVertexAttribArray(location);if(location===1)gl.vertexAttrib3f(location,0,1,0);else if(location===11)gl.vertexAttrib4f(location,1,1,1,1);else gl.vertexAttrib2f(location,0,0);return;}
      let a=accessors[ai];gl.enableVertexAttribArray(location);
      if(a.sparse||a.bufferView===undefined){newBuffer(gl.ARRAY_BUFFER,denseAccessor(ai));gl.vertexAttribPointer(location,components,gl.FLOAT,false,0,0);}else{let v=viewInfo(a.bufferView);gl.bindBuffer(gl.ARRAY_BUFFER,bufferGPU(a.bufferView));gl.vertexAttribPointer(location,components,a.componentType,!!a.normalized,v.byteStride||0,a.byteOffset||0);}gl.vertexAttribDivisor(location,0);
    }
    for(const g of work){
      const vao=gl.createVertexArray();resources.vaos.push(vao);gl.bindVertexArray(vao);let indexType=null,indexOffset=0;
      if(g.packedVertices){newBuffer(gl.ARRAY_BUFFER,g.packedVertices);for(const [loc,count,offset] of [[0,3,0],[1,3,12],[2,2,24],[11,4,32]]){gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,count,gl.FLOAT,false,48,offset);gl.vertexAttribDivisor(loc,0);}newBuffer(gl.ELEMENT_ARRAY_BUFFER,g.packedIndices);indexType=gl.UNSIGNED_INT;}
      else{const p=g.primitive;bindAttribute(p.attributes.POSITION,0,3);bindAttribute(p.attributes.NORMAL,1,3);bindAttribute(p.attributes.TEXCOORD_0,2,2);bindAttribute(p.attributes.COLOR_0,11,p.attributes.COLOR_0!==undefined?widths[accessors[p.attributes.COLOR_0].type]:4);if(p.indices!==undefined){const a=accessors[p.indices];if(a.sparse||a.bufferView===undefined){newBuffer(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(denseAccessor(p.indices)));indexType=gl.UNSIGNED_INT;}else{gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,bufferGPU(a.bufferView,gl.ELEMENT_ARRAY_BUFFER));indexType=a.componentType;indexOffset=a.byteOffset||0;}}}
      const transforms=new Float32Array(g.instances.length*26);let center=boundsCenter(g.bounds);
      for(let i=0;i<g.instances.length;i++){const m=g.instances[i],at=i*26;transforms.set(m,at);transforms.set(normalMatrix(m),at+16);transforms[at+25]=determinant(m)<0?-1:1;}
      newBuffer(gl.ARRAY_BUFFER,transforms);
      for(let column=0;column<4;column++){const loc=3+column;gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,4,gl.FLOAT,false,104,column*16);gl.vertexAttribDivisor(loc,1);}
      for(let column=0;column<3;column++){const loc=7+column;gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,3,gl.FLOAT,false,104,64+column*12);gl.vertexAttribDivisor(loc,1);}
      gl.enableVertexAttribArray(10);gl.vertexAttribPointer(10,1,gl.FLOAT,false,104,100);gl.vertexAttribDivisor(10,1);
      finalDraws.push({vao,indexType,indexOffset,count:g.count,mode:g.mode,instanceCount:g.instances.length,color:g.color,emission:g.emission,texture:g.texture,cut:g.cut,blend:g.blend,roughness:g.roughness,metallic:g.metallic,materialKey:g.materialKey,hasNormals:g.hasNormals,groundMaterial:g.groundMaterial,surfaceCode:g.surfaceCode,mainTreeLeaf:g.mainTreeLeaf,localRoomSurface:g.localRoomSurface,center,bounds:g.bounds,radius:boundsRadius(g.bounds),triangles:(g.mode===4?Math.floor(g.count/3):Math.max(0,g.count-2))*g.instances.length,assetKey});
      if(finalDraws.length%40===0){await yieldFrame();if(ticket!==generation)throw cancelled();}
    }
    gl.bindVertexArray(null);if(ticket!==generation)throw cancelled();
    return {resources,draws:finalDraws,opaque:finalDraws.filter(g=>!g.blend).sort((a,b)=>a.materialKey.localeCompare(b.materialKey)),
            transparent:finalDraws.filter(g=>g.blend),sourceCount,triangles,bytes:buffer.byteLength,name};
  }catch(e){dispose(resources);if(ticket!==generation)throw cancelled();throw e;}
}
