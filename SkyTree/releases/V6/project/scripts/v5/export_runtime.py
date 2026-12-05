"""Build actual four-quality game assets from the saved V5 native scene.

Blender 4.3.2:
  blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v5/export_runtime.py

The native file is never saved by this module. Geometry is evaluated at the
base state, reduced in temporary meshes, grouped into spatial batches, and
written as standard glTF 2.0 binary files without third-party extensions.
"""
import bpy,base64,gc,hashlib,json,math,struct,time,sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
COLLECTIONS=('TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS','PROPS_V2')
QUALITY={
 'mobile':{'label':'手機 · 輕量','ratio':.13,'leaf_keep':.20,'leaf_scale':1.34,'grass_keep':.08,'grass_radius':42,'furrow_keep':0.,'pixels':900000,'target_fps':30},
 'standard':{'label':'電腦 · 普通','ratio':.34,'leaf_keep':.48,'leaf_scale':1.14,'grass_keep':.26,'grass_radius':70,'furrow_keep':.20,'pixels':2000000,'target_fps':60},
 'high':{'label':'電腦 · 高','ratio':.62,'leaf_keep':.74,'leaf_scale':1.045,'grass_keep':.56,'grass_radius':100,'furrow_keep':.55,'pixels':3700000,'target_fps':60},
 'ultra':{'label':'電腦 · 超高','ratio':1.,'leaf_keep':1.,'leaf_scale':1.,'grass_keep':1.,'grass_radius':250,'furrow_keep':1.,'pixels':8300000,'target_fps':60},
}
TRANSFORM=np.array([[1,0,0],[0,0,1],[0,-1,0]],dtype=np.float32)

def stable_fraction(name):
 return int.from_bytes(hashlib.blake2b(name.encode(),digest_size=4).digest(),'little')/4294967296.

def extract_mesh(ob,depsgraph,cache):
 plain=ob.type=='MESH' and not ob.modifiers and not ob.data.shape_keys
 key=('mesh',ob.data.as_pointer()) if plain else ('evaluated',ob.as_pointer())
 if key in cache:return cache[key]
 ev=ob.evaluated_get(depsgraph);me=ob.data if plain else ev.to_mesh(preserve_all_data_layers=True,depsgraph=depsgraph)
 me.calc_loop_triangles()
 co=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
 tri=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',tri);tri=tri.reshape(-1,3)
 pi=np.empty(len(me.loop_triangles),dtype=np.int32);me.loop_triangles.foreach_get('polygon_index',pi)
 mids=np.empty(len(me.polygons),dtype=np.int32);me.polygons.foreach_get('material_index',mids)
 smooth=np.empty(len(me.polygons),dtype=bool);me.polygons.foreach_get('use_smooth',smooth)
 mats=list(me.materials);colors=[];names=[]
 for m in mats or [None]:
  colors.append(tuple(m.diffuse_color) if m else (.5,.5,.5,1.));names.append(m.name if m else 'Default')
 data={'co':co,'tri':tri,'mi':mids[pi] if len(pi) else np.empty(0,dtype=np.int32),'smooth':smooth[pi] if len(pi) else np.empty(0,dtype=bool),
       'colors':np.array(colors,dtype=np.float32),'material_names':names,'leaf_ids':None,'leaf_roles':None,'leaf_bases':None}
 if 'v5_leaf_id' in me.attributes:
  a=np.empty(len(me.polygons),dtype=np.int32);me.attributes['v5_leaf_id'].data.foreach_get('value',a);data['leaf_ids']=a[pi]
  if 'v5_leaf_role' in me.attributes:
   a=np.empty(len(me.polygons),dtype=np.int32);me.attributes['v5_leaf_role'].data.foreach_get('value',a);data['leaf_roles']=a[pi]
  if 'v5_leaf_base' in me.attributes:
   a=np.empty(len(me.vertices)*3,dtype=np.float32);me.attributes['v5_leaf_base'].data.foreach_get('vector',a);data['leaf_bases']=a.reshape(-1,3)
 if not plain:ev.to_mesh_clear()
 cache[key]=data;return data

def category(ob,collections):
 n=ob.name
 if 'INTERIOR' in collections:return 'interior','interior'
 if 'TREE_FOLIAGE' in collections:return 'core','foliage' if ob.get('v5_leaf_count',0) else 'branch'
 if 'TREE_STRUCTURE' in collections:return 'core','trunk' if n=='SkyTree_MainTrunk_Hollow' else 'branch'
 if 'TREEHOUSE' in collections:
  return 'core','house' if n.startswith('V4_Bay_') else 'entry'
 if n=='Terrain_Main':return 'core','ground'
 if n.startswith(('Road_','Courtyard_')) and 'TERRAIN_PATHS' in collections:return 'core','road'
 if n.startswith('Field_Patch'):return 'core','field'
 if n.startswith('Field_Furrow'):return 'distant','furrow'
 if n.startswith('Horizon_'):return 'distant','horizon'
 pos=ob.matrix_world.translation;r=math.hypot(pos.x,pos.y)
 return ('distant' if r>72 else 'courtyard'),('grass' if n.startswith('Grass_') or ob.get('v5_batch_kind')=='grass' else 'vegetation' if any(s in n for s in ('LeafCluster','Flowers','Flowerbed_Plant','Cypress')) else 'props')

def batch_key(ob,zone,kind):
 p=ob.matrix_world.translation
 if kind=='foliage':return (zone,kind,str(ob.get('v5_crown_index',ob.name)))
 if kind in ('trunk','ground','road','field'):return (zone,kind,'main')
 if kind=='house':return (zone,kind,'_'.join(ob.name.split('_')[:3]))
 if kind=='entry':return (zone,kind,'entry')
 cell=7 if zone=='interior' else 14 if zone=='courtyard' else 56 if zone=='distant' else 18
 return (zone,kind,str((math.floor(p.x/cell),math.floor(p.y/cell))))

def palette_kind(name,alpha,quality):
 low=name.lower()
 if 'glass' in low or 'glaz' in low:return 'glass'
 if any(x in low for x in ('emission','glow','lamp_light','lantern_light')):return 'light'
 if quality!='mobile' and any(x in low for x in ('metal','brass','bronze','gold','iron')):return 'metal'
 return 'opaque'

def source_list(scene):
 result={}
 for name in COLLECTIONS:
  col=bpy.data.collections.get(name)
  if not col:continue
  for ob in col.all_objects:
   if ob.type not in ('MESH','CURVE') or ob.hide_render or ob.hide_get() or ob.hide_viewport:continue
   if ob.name.startswith(('Snow_','Autumn_')) or 'Ground_Frost' in ob.name:continue
   if abs(ob.matrix_world.determinant())<1e-10:continue
   result[ob.as_pointer()]=ob
 return sorted(result.values(),key=lambda o:o.name)

def include_source(ob,kind,quality):
 q=QUALITY[quality];n=ob.name;r=math.hypot(ob.matrix_world.translation.x,ob.matrix_world.translation.y)
 if kind=='grass':
  # Native combined far-grass batches are spatially compact. Their triangles
  # are reduced below; uncombined individual tufts also use stable thinning.
  if r>q['grass_radius']:return False
  if not ob.get('v5_batch_kind') and stable_fraction(n)>q['grass_keep']:return False
 if kind=='furrow' and stable_fraction(n)>q['furrow_keep']:return False
 if n.startswith('V3_Bark_Flute') and stable_fraction(n)>{'mobile':.25,'standard':.5,'high':.8,'ultra':1}[quality]:return False
 if n.startswith('Ground_Pebble') and stable_fraction(n)>{'mobile':.22,'standard':.5,'high':.8,'ultra':1}[quality]:return False
 return True

def build_raw_groups(sources,cache,quality,depsgraph):
 groups={};counts={'included_sources':0,'omitted_sources':0,'retained_leaves':0}
 q=QUALITY[quality]
 for ob in sources:
  cols={c.name for c in ob.users_collection};zone,kind=category(ob,cols)
  if not include_source(ob,kind,quality):counts['omitted_sources']+=1;continue
  data=extract_mesh(ob,depsgraph,cache)
  if not len(data['tri']):continue
  tri=data['tri'];co=data['co'];mi=data['mi'];sm=data['smooth']
  if data['leaf_ids'] is not None:
   ids=data['leaf_ids'].astype(np.uint64);role=data['leaf_roles']
   fraction=((ids*2654435761+1013904223)&0xffffffff)/4294967296.
   # Boundary leaves have a modest preference; every crown remains present.
   threshold=np.full(len(ids),q['leaf_keep'],dtype=np.float32)
   if role is not None:threshold=np.clip(threshold+np.where(role==2,.10,np.where(role==0,-.04,0.)),0,1)
   if quality=='ultra':threshold[:]=1
   keep=fraction<threshold;tri=tri[keep];mi=mi[keep];sm=sm[keep]
   counts['retained_leaves']+=len(np.unique(data['leaf_ids'][keep]))
   if data['leaf_bases'] is not None:
    co=data['leaf_bases']+(co-data['leaf_bases'])*q['leaf_scale']
  elif kind=='grass' and ob.get('v5_batch_kind') and quality!='ultra':
   # Combined native grass consists of disconnected tufts. Stable component
   # thinning is performed by the subsequent decimation, not random triangles.
   pass
  if not len(tri):continue
  matrix=np.array(ob.evaluated_get(depsgraph).matrix_world,dtype=np.float32)
  world=co@matrix[:3,:3].T+matrix[:3,3]
  # Singular weather scales and any degenerate faces are not runtime geometry.
  area=np.linalg.norm(np.cross(world[tri[:,1]]-world[tri[:,0]],world[tri[:,2]]-world[tri[:,0]]),axis=1)
  valid=area>1e-9;tri=tri[valid];mi=mi[valid];sm=sm[valid]
  if not len(tri):continue
  used,inv=np.unique(tri.reshape(-1),return_inverse=True);world=world[used];tri=inv.reshape(-1,3)
  key=batch_key(ob,zone,kind)
  group=groups.setdefault(key,{'co':[],'tri':[],'mi':[],'smooth':[],'materials':[],'source_names':[],'offset':0,'kind':kind,'zone':zone,'key':key})
  mat_off=len(group['materials'])
  group['materials']+=list(zip(data['material_names'],data['colors'].tolist()))
  group['co'].append(world);group['tri'].append(tri+group['offset']);group['mi'].append(mi+mat_off);group['smooth'].append(sm)
  group['offset']+=len(world);group['source_names'].append(ob.name);counts['included_sources']+=1
 return groups,counts

def reduction(kind,quality):
 q=QUALITY[quality]['ratio']
 if quality=='ultra':return 1.
 if kind=='foliage':return 1. # Whole leaves were selected; never collapse their shells.
 if kind=='ground':return {'mobile':.07,'standard':.18,'high':.48}[quality]
 if kind=='road':return {'mobile':.32,'standard':.55,'high':.82}[quality]
 if kind=='field':return {'mobile':.34,'standard':.6,'high':.8}[quality]
 if kind=='entry':return {'mobile':.42,'standard':.65,'high':.85}[quality]
 if kind=='interior':return max(q,.26)
 if kind=='vegetation':return q*.74
 if kind=='grass':return max(.08,q*.7)
 return q

def reduce_group(group,quality,temp_scene):
 vs=np.concatenate(group['co']);tri=np.concatenate(group['tri']);mi=np.concatenate(group['mi']);smooth=np.concatenate(group['smooth'])
 me=bpy.data.meshes.new('V5_Runtime_Reduction');me.from_pydata(vs.tolist(),[],tri.tolist());me.update()
 # Keeping source material slots makes decimation preserve color boundaries.
 material_cache={}
 for index,(name,color) in enumerate(group['materials']):
  material=material_cache.get(name)
  if material is None:
   material=bpy.data.materials.get(name)
   if material is None:
    material=bpy.data.materials.new('V5_Runtime_Temporary_'+name);material.diffuse_color=color
   material_cache[name]=material
  me.materials.append(material)
 me.polygons.foreach_set('material_index',mi);me.polygons.foreach_set('use_smooth',smooth)
 ob=bpy.data.objects.new('V5_Runtime_Temporary',me);temp_scene.collection.objects.link(ob)
 ratio=reduction(group['kind'],quality)
 if ratio<.999 and len(tri)>40:
  mod=ob.modifiers.new('Runtime geometry budget','DECIMATE');mod.decimate_type='COLLAPSE';mod.ratio=ratio;mod.use_collapse_triangulate=True
  # Door, circular windows and lower trunk remain readable. The source Master
  # is unchanged; this boundary weight only affects runtime copies.
  if group['kind']=='trunk':
   vg=ob.vertex_groups.new(name='Entry_and_windows')
   important=[i for i,v in enumerate(me.vertices) if .2<v.co.z<6.2 and abs(v.co.x)<3.5 and v.co.y<-.8]
   # Higher collapse weights mean earlier reduction. Keep every vertex
   # eligible, then lower the entrance weights so its openings have priority.
   # An entrance-only group incorrectly protects the rest of the entire trunk.
   vg.add(list(range(len(me.vertices))),1.,'REPLACE')
   if important:vg.add(important,.12,'REPLACE')
   mod.vertex_group=vg.name;mod.vertex_group_factor=1.
 bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());out=ev.to_mesh()
 out.calc_loop_triangles()
 positions=np.empty(len(out.vertices)*3,dtype=np.float32);out.vertices.foreach_get('co',positions);positions=positions.reshape(-1,3)
 tris=np.empty(len(out.loop_triangles)*3,dtype=np.int32);out.loop_triangles.foreach_get('vertices',tris);tris=tris.reshape(-1,3)
 loops=np.empty(len(out.loop_triangles)*3,dtype=np.int32);out.loop_triangles.foreach_get('loops',loops);loops=loops.reshape(-1,3)
 pi=np.empty(len(out.loop_triangles),dtype=np.int32);out.loop_triangles.foreach_get('polygon_index',pi)
 mids=np.empty(len(out.polygons),dtype=np.int32);out.polygons.foreach_get('material_index',mids);mids=mids[pi]
 normals=np.empty(len(out.corner_normals)*3,dtype=np.float32);out.corner_normals.foreach_get('vector',normals);normals=normals.reshape(-1,3)[loops.reshape(-1)]
 corner_positions=positions[tris.reshape(-1)]
 palette=np.array([m[1] for m in group['materials']],dtype=np.float32)
 base=palette[np.clip(mids,0,len(palette)-1)].repeat(3,axis=0)
 # Deliberate broad painted variation, never screenshot texture or noisy bump.
 x,y,z=corner_positions.T
 painted=.97+.025*np.sin(x*.23+y*.17)+.018*np.cos(z*.41-y*.11)
 # A restrained contact/underside value grade complements runtime direct
 # shadows. This is an authored approximation, not a baked ray-traced GI claim.
 underside=np.clip(normals[:,2]*.5+.5,0,1)
 shade=.86+.14*underside
 if group['kind'] in ('ground','road','field'):
  r=np.hypot(x,y);canopy=np.exp(-((r/24.)**4));shade*=1-.16*canopy
 if group['kind']=='trunk':shade*=.90+.10*np.clip(z/9.,0,1)
 colors=np.clip(base[:,:3]*(painted*shade)[:,None],0,1)
 rgba=np.concatenate([colors,np.ones((len(colors),1),dtype=np.float32)],axis=1)
 pos_yup=corner_positions@TRANSFORM.T;normal_yup=normals@TRANSFORM.T
 kinds=np.array([palette_kind(group['materials'][int(m)][0],group['materials'][int(m)][1][3],quality) for m in mids],dtype=object)
 result={'name':'V5_'+group['zone']+'_'+group['kind']+'_'+str(group['key'][2]),'zone':group['zone'],'kind':group['kind'],
         'source_objects':len(group['source_names']),'source_triangles':int(len(tri)),
         'positions':pos_yup,'normals':normal_yup,'colors':np.rint(rgba*255).astype(np.uint8),'palette_kinds':kinds,
         'bounds':[pos_yup.min(axis=0).tolist(),pos_yup.max(axis=0).tolist()]}
 ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me)
 return result

class GLBWriter:
 def __init__(self):
  self.bin=bytearray();self.doc={'asset':{'version':'2.0','generator':'SkyTree V5 native geometry production'},'scene':0,'scenes':[{'nodes':[]}],
   'nodes':[],'meshes':[],'materials':[],'buffers':[{'byteLength':0}],'bufferViews':[],'accessors':[]};self.mats={};self.triangles=0;self.vertices=0;self.draws=0
 def array(self,array,component,kind,target,normalized=False,minmax=False):
  while len(self.bin)%4:self.bin.append(0)
  a=np.ascontiguousarray(array);start=len(self.bin);self.bin.extend(a.tobytes())
  view=len(self.doc['bufferViews']);self.doc['bufferViews'].append({'buffer':0,'byteOffset':start,'byteLength':a.nbytes,'target':target})
  acc={'bufferView':view,'componentType':component,'count':int(len(a)),'type':kind}
  if normalized:acc['normalized']=True
  if minmax:acc.update({'min':a.min(axis=0).tolist(),'max':a.max(axis=0).tolist()})
  index=len(self.doc['accessors']);self.doc['accessors'].append(acc);return index
 def material(self,kind):
  if kind in self.mats:return self.mats[kind]
  m={'name':'V5_VertexPaint_'+kind,'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'roughnessFactor':.82,'metallicFactor':0},'doubleSided':False}
  if kind=='glass':m.update({'alphaMode':'BLEND','doubleSided':True});m['pbrMetallicRoughness'].update({'baseColorFactor':[1,1,1,.35],'roughnessFactor':.14})
  if kind=='metal':m['pbrMetallicRoughness'].update({'roughnessFactor':.38,'metallicFactor':.35})
  if kind=='light':m['emissiveFactor']=[.65,.38,.12]
  i=len(self.doc['materials']);self.doc['materials'].append(m);self.mats[kind]=i;return i
 def add(self,g):
  primitives=[]
  for kind in sorted(set(g['palette_kinds'])):
   faces=np.flatnonzero(g['palette_kinds']==kind);corners=(faces[:,None]*3+np.arange(3)).reshape(-1)
   p=g['positions'][corners].astype('<f4');n=g['normals'][corners].astype('<f4');c=g['colors'][corners]
   # Exact vertex deduplication preserves split normals and painted colors.
   packed=np.empty(len(p),dtype=[('p','<f4',3),('n','<f4',3),('c','u1',4)]);packed['p']=p;packed['n']=n;packed['c']=c
   unique,inv=np.unique(packed,return_inverse=True)
   idx=inv.astype('<u2' if len(unique)<=65535 else '<u4');component=5123 if idx.dtype.itemsize==2 else 5125
   attrs={'POSITION':self.array(unique['p'],5126,'VEC3',34962,minmax=True),'NORMAL':self.array(unique['n'],5126,'VEC3',34962),
          'COLOR_0':self.array(unique['c'],5121,'VEC4',34962,normalized=True)}
   primitives.append({'attributes':attrs,'indices':self.array(idx,component,'SCALAR',34963),'material':self.material(kind),'mode':4})
   self.triangles+=len(idx)//3;self.vertices+=len(unique);self.draws+=1
  mesh=len(self.doc['meshes']);self.doc['meshes'].append({'name':g['name'],'primitives':primitives})
  node=len(self.doc['nodes']);self.doc['nodes'].append({'name':g['name'],'mesh':mesh,'extras':{'zone':g['zone'],'kind':g['kind'],
   'foliage':g['kind'] in ('foliage','grass'),'bounds':g['bounds'],'source_objects':g['source_objects']}});self.doc['scenes'][0]['nodes'].append(node)
 def write(self,path):
  path.parent.mkdir(parents=True,exist_ok=True)
  self.doc['buffers'][0]['byteLength']=len(self.bin)
  js=json.dumps(self.doc,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*((-len(js))%4)
  bb=bytes(self.bin);bb+=b'\0'*((-len(bb))%4)
  total=12+8+len(js)+8+len(bb)
  with path.open('wb') as f:f.write(struct.pack('<4sII',b'glTF',2,total));f.write(struct.pack('<I4s',len(js),b'JSON'));f.write(js);f.write(struct.pack('<I4s',len(bb),b'BIN\0'));f.write(bb)
  return {'bytes':path.stat().st_size,'triangles':int(self.triangles),'vertices':int(self.vertices),'draw_primitives':int(self.draws),'mesh_nodes':len(self.doc['nodes']),
          'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def baseline(path):
 if not path.is_file():return None
 with path.open('rb') as f:
  f.read(12);size,typ=struct.unpack('<I4s',f.read(8));doc=json.loads(f.read(size))
 total=0;draws=0
 for n in doc.get('nodes',[]):
  if 'mesh' not in n:continue
  for p in doc['meshes'][n['mesh']]['primitives']:
   count=doc['accessors'][p['indices']]['count'] if 'indices' in p else doc['accessors'][p['attributes']['POSITION']]['count']
   total+=count//3;draws+=1
 return {'file_bytes':path.stat().st_size,'triangles_counting_nodes':total,'mesh_nodes':sum('mesh' in n for n in doc.get('nodes',[])),
         'draw_primitives_before_viewer_batching':draws,'note':'Static glTF content counts, not measured frame time; V4 viewer may batch some draws.'}

def main():
 started=time.monotonic();scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 (ROOT/'reports/v5').mkdir(parents=True,exist_ok=True);(ROOT/'runtime').mkdir(exist_ok=True)
 baseline_path=ROOT/'reports/v5/baseline_runtime_v4.json'
 if not baseline_path.exists():baseline_path.write_text(json.dumps(baseline(ROOT/'exports/SkyTree_Base.glb'),indent=2)+'\n')
 sources=source_list(scene);cache={};depsgraph=bpy.context.evaluated_depsgraph_get();source_scene=scene
 manifest={'version':'V5','units':'meters','up_axis':'Y','coordinate_transform':'Blender (x,y,z) -> glTF (x,z,-y)',
  'default_quality':{'mobile':'mobile','desktop':'standard'},'qualities':{},'native_file':'SkyTree_Master.blend',
  'performance_claim':'All counts are actual produced asset counts. Target FPS and pixel budgets are settings, not device benchmarks.',
  'runtime_scope':'Independent quality geometry, lazy zone loading, common navigation data. Native Blender environment remains the full feature version.'}
 report={'version':'V5','blender_version':bpy.app.version_string,'qualities':{},'baseline_v4':json.loads(baseline_path.read_text())}
 for quality,q in QUALITY.items():
  t=time.monotonic();bpy.context.window.scene=source_scene;source_scene.frame_set(1);bpy.context.view_layer.update();depsgraph=bpy.context.evaluated_depsgraph_get()
  raw,counts=build_raw_groups(sources,cache,quality,depsgraph)
  temp=bpy.data.scenes.new('V5_Temporary_Runtime_'+quality);bpy.context.window.scene=temp
  groups=[]
  for i,g in enumerate(raw.values()):
   groups.append(reduce_group(g,quality,temp))
   if i%25==0:print('V5_RUNTIME_GROUP',quality,i,len(raw),flush=True)
  del raw;gc.collect()
  profile={'label':q['label'],'pixel_cap':q['pixels'],'target_fps':q['target_fps'],'zones':{},'complete_glb':'/exports/SkyTree_'+quality.capitalize()+'.glb'}
  for zone in ('core','interior','courtyard','distant'):
   writer=GLBWriter();zg=[g for g in groups if g['zone']==zone]
   for g in zg:writer.add(g)
   path=ROOT/'runtime'/quality/(zone+'.glb');stats=writer.write(path)
   bounds=[np.min([g['bounds'][0] for g in zg],axis=0).tolist(),np.max([g['bounds'][1] for g in zg],axis=0).tolist()] if zg else [[0,0,0],[0,0,0]]
   profile['zones'][zone]={'url':'/runtime/'+quality+'/'+zone+'.glb',**stats,'bounds':bounds}
   del writer
  writer=GLBWriter()
  for g in groups:writer.add(g)
  path=ROOT/'exports'/('SkyTree_'+quality.capitalize()+'.glb');full=writer.write(path)
  profile['total_bytes']=sum(x['bytes'] for x in profile['zones'].values());profile['total_triangles']=full['triangles'];profile['total_draw_primitives']=full['draw_primitives']
  profile['triangles_by_kind']={kind:sum(len(g['positions'])//3 for g in groups if g['kind']==kind) for kind in sorted({g['kind'] for g in groups})}
  profile['whole_model']=full;profile['leaf_instances']=counts['retained_leaves']
  manifest['qualities'][quality]=profile;report['qualities'][quality]={'source_selection':counts,'whole_model':full,'zones':profile['zones'],'triangles_by_kind':profile['triangles_by_kind'],'production_seconds':round(time.monotonic()-t,3)}
  print('V5_RUNTIME_EXPORTED',quality,json.dumps({'triangles':full['triangles'],'bytes':full['bytes'],'nodes':full['mesh_nodes'],'leaves':counts['retained_leaves']}),flush=True)
  del writer,groups;bpy.context.window.scene=source_scene;bpy.data.scenes.remove(temp);gc.collect()
 import shutil
 shutil.copy2(ROOT/'exports/SkyTree_Standard.glb',ROOT/'exports/SkyTree_Base.glb')
 nav_path=ROOT/'runtime/navigation.json'
 if nav_path.exists():manifest['navigation']=json.loads(nav_path.read_text())
 else:manifest['navigation']={'enabled':False,'reason':'Navigation production has not been merged yet.'}
 (ROOT/'runtime/runtime_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+'\n')
 report['production_seconds']=round(time.monotonic()-started,3);report['native_master_modified']=False
 (ROOT/'reports/v5/runtime_asset_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('V5_RUNTIME_COMPLETE',report['production_seconds'],flush=True)

if __name__=='__main__':main()
