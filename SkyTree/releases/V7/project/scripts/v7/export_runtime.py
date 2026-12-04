"""Build actual four-quality game assets from the saved V7 native scene.

Blender 4.3.2:
  blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v7/export_runtime.py

The native file is never saved by this module. Geometry is evaluated at the
base state, reduced in temporary meshes, grouped into spatial batches, and
written as standard glTF 2.0 binary files without third-party extensions.
"""
import bpy,base64,gc,hashlib,json,math,struct,time,sys
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runtime_materials_v7 import FAMILIES,TEXTURED,TEXTURE_SIZES,PORTRAIT_TEXTURE_SIZES,family,texture_bytes,projected_uv,portrait_index

ROOT=Path(__file__).resolve().parents[2]
COLLECTIONS=('TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS','PROPS_V2')
QUALITY={
 'mobile':{'label':'手機 · 輕量','ratio':.13,'leaf_keep':.54,'leaf_scale':1.18,'grass_keep':.08,'grass_radius':42,'furrow_keep':0.,'pixels':900000,'target_fps':30},
 'standard':{'label':'電腦 · 普通','ratio':.34,'leaf_keep':.72,'leaf_scale':1.08,'grass_keep':.26,'grass_radius':70,'furrow_keep':.20,'pixels':2000000,'target_fps':60},
 'high':{'label':'電腦 · 高','ratio':.62,'leaf_keep':.88,'leaf_scale':1.025,'grass_keep':.56,'grass_radius':100,'furrow_keep':.55,'pixels':3700000,'target_fps':60},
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
       'colors':np.array(colors,dtype=np.float32),'material_names':names,'leaf_ids':None,'leaf_roles':None,'leaf_bases':None,'leaf_groups':None,'leaf_ranks':None,'uv':None,'generated_xz_uv':None,'corner_normals':None}
 if any(portrait_index(name) is not None for name in names):
  # Blender Generated coordinates normalize the ORIGINAL mesh in local space.
  # Rotation, placement and combined runtime batching must not change the art.
  original=np.array([v.co[:] for v in ob.data.vertices],dtype=np.float32)
  lo=original.min(axis=0);hi=original.max(axis=0)
  generated=(co[:,[0,2]]-lo[[0,2]])/np.maximum(hi[[0,2]]-lo[[0,2]],1e-8)
  generated[:,1]=1.-generated[:,1] # glTF image origin is the top-left corner.
  data['generated_xz_uv']=generated
 if me.uv_layers.active:
  uv=np.empty(len(me.loops)*2,dtype=np.float32);me.uv_layers.active.data.foreach_get('uv',uv)
  loops=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('loops',loops)
  data['uv']=uv.reshape(-1,2)[loops].reshape(-1,3,2)
 if 'v5_leaf_id' in me.attributes:
  loops=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('loops',loops)
  cn=np.empty(len(me.corner_normals)*3,dtype=np.float32);me.corner_normals.foreach_get('vector',cn)
  data['corner_normals']=cn.reshape(-1,3)[loops].reshape(-1,3,3)
  a=np.empty(len(me.polygons),dtype=np.int32);me.attributes['v5_leaf_id'].data.foreach_get('value',a);data['leaf_ids']=a[pi]
  for attribute,key in [('v5_leaf_group','leaf_groups'),('v6_leaf_rank','leaf_ranks'),('v7_leaf_rank','leaf_ranks')]:
   if attribute in me.attributes:
    a=np.empty(len(me.polygons),dtype=np.int32);me.attributes[attribute].data.foreach_get('value',a);data[key]=a[pi]
  if 'v5_leaf_role' in me.attributes:
   a=np.empty(len(me.polygons),dtype=np.int32);me.attributes['v5_leaf_role'].data.foreach_get('value',a);data['leaf_roles']=a[pi]
  if 'v5_leaf_base' in me.attributes:
   a=np.empty(len(me.vertices)*3,dtype=np.float32);me.attributes['v5_leaf_base'].data.foreach_get('vector',a);data['leaf_bases']=a.reshape(-1,3)
 if not plain:ev.to_mesh_clear()
 cache[key]=data;return data

def category(ob,collections):
 n=ob.name
 if 'INTERIOR' in collections:
  return 'interior','portrait' if ob.get('v7_role')=='source_portrait_authored_shapes' else 'interior'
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

@lru_cache(maxsize=1)
def single_shoot_batch_map():
 """Only C's report-confirmed small shoots share a primary-branch/layer batch.

 The original V5 lobes and 35 complete added branch patches keep their native
 crown indices. Missing metadata leaves the previous per-object batching in
 place; grouping never changes whole-leaf selection, coordinates or normals.
 """
 path=ROOT/'reports/v7/canopy_v7.json'
 if not path.is_file():return {}
 report=json.loads(path.read_text())
 if report.get('version')!='V7':return {}
 result={}
 for row in report.get('patches',[]):
  if row.get('exact_single_short_shoot_subset') is not True or row.get('status')!='created':continue
  placement=row.get('placement_basis') or {}
  primary,layer=placement.get('source_primary'),row.get('layer')
  if not isinstance(primary,str) or not primary or not isinstance(layer,str) or not layer:continue
  for name in row.get('objects',[]):
   if not isinstance(name,str) or not name.startswith('V7_LowerLeaves_'):continue
   suffix=name[len('V7_LowerLeaves_'):]
   if suffix.isdigit() and int(suffix)>=35:result[name]=(primary,layer)
 return result


def batch_key(ob,zone,kind):
 p=ob.matrix_world.translation
 if kind=='foliage':
  shoot=single_shoot_batch_map().get(ob.name)
  if shoot:return (zone,kind,'SingleShoots__'+shoot[0]+'__'+shoot[1])
  return (zone,kind,str(ob.get('v5_crown_index',ob.name)))
 if kind in ('trunk','ground','road','field'):return (zone,kind,'main')
 if kind=='house':return (zone,kind,'_'.join(ob.name.split('_')[:3]))
 if kind=='entry':return (zone,kind,'entry')
 cell=7 if zone=='interior' else 14 if zone=='courtyard' else 56 if zone=='distant' else 18
 return (zone,kind,str((math.floor(p.x/cell),math.floor(p.y/cell))))

@lru_cache(maxsize=2048)
def palette_kind(name,alpha,quality):
 return family(name,bpy.data.materials.get(name))


@lru_cache(maxsize=2048)
def material_key(name,alpha,quality):
 material=bpy.data.materials.get(name);kind=family(name,material)
 portrait=portrait_index(name)
 if portrait is not None:kind='portrait_%02d'%portrait
 # Preserve the authored matte clay versus glazed cup, and oiled versus worn
 # timber. Binning to 0.05 keeps material batches practical on mobile.
 if material and material.use_nodes:
  bsdf=next((node for node in material.node_tree.nodes if node.type=='BSDF_PRINCIPLED'),None)
  if bsdf:
   roughness=float(bsdf.inputs['Roughness'].default_value)
   return kind+'__r'+str(int(round(max(.05,min(1.,roughness))*20)))
 return kind


def coverage_selection(data,quality):
 """Select a balanced minimum per actual botanical group, never random faces."""
 ids,first=np.unique(data['leaf_ids'],return_index=True)
 groups=data['leaf_groups'][first] if data['leaf_groups'] is not None else ids//14
 roles=data['leaf_roles'][first] if data['leaf_roles'] is not None else np.ones(len(ids),dtype=np.int32)
 ranks=data['leaf_ranks'][first] if data['leaf_ranks'] is not None else ((ids.astype(np.uint64)*2654435761+1013904223)&0xffffffff)
 chosen=[];counts=[]
 for group in np.unique(groups):
  members=np.flatnonzero(groups==group)
  keep=QUALITY[quality]['leaf_keep']
  if np.any(roles[members]==3):keep=max(keep,{'mobile':.68,'standard':.84,'high':.95,'ultra':1.}[quality])
  elif np.any(roles[members]==2):keep=min(1.,keep+.04)
  number=len(members) if quality=='ultra' else max(3,int(math.ceil(len(members)*keep)))
  selected=members[np.lexsort((ids[members],ranks[members]))[:number]]
  chosen.extend(ids[selected].tolist());counts.append((len(members),len(selected)))
 return np.isin(data['leaf_ids'],np.array(chosen,dtype=ids.dtype)),counts


@lru_cache(maxsize=1)
def architecture_exclusions():
 """The canopy builder records measured evaluated architecture in world space."""
 path=ROOT/'reports/v7/canopy_v7.json'
 if not path.is_file():return []
 record=json.loads(path.read_text())
 return record.get('architecture_exclusions',[])


def clearance_scaled_leaves(ob,data,scale,depsgraph,retained_ids):
 """Constrain LOD growth using the same actual V7 architecture as native leaves.

 No guessed V6 house boxes are used. Missing production volumes simply disable
 enlargement. The original V5 leaves remain untouched when no safe growth is
 possible; this is a local LOD constraint, not a global collision claim.
 """
 bases=data['leaf_bases'];native=data['co'];delta=native-bases
 if scale<=1:return native,0
 volumes=architecture_exclusions()
 if not volumes:return native,len(retained_ids)
 matrix=np.array(ob.evaluated_get(depsgraph).matrix_world,dtype=np.float32)
 transforms=[]
 for row in volumes:
  inverse=row.get('inverse_world_matrix_rows');bounds=row.get('exclusion_local_bounds_m')
  if inverse is not None and bounds is not None:
   transforms.append((np.array(inverse,dtype=np.float32)@matrix,np.array(bounds,dtype=np.float32)))
 if not transforms:return native,len(retained_ids)
 vertex_ids=np.full(len(native),-1,dtype=np.int64)
 vertex_ids[data['tri'].reshape(-1)]=np.repeat(data['leaf_ids'],3)
 all_ids,leaf_index=np.unique(vertex_ids,return_inverse=True)
 selected=np.isin(all_ids,retained_ids)&(all_ids>=0)
 result=bases+delta*scale;limited=set()
 for fraction in (.75,.50,.25,0.):
  blocked=np.zeros(len(all_ids),dtype=bool)
  for transform,bounds in transforms:
   local=result@transform[:3,:3].T+transform[:3,3]
   lo=np.full((len(all_ids),3),np.inf,dtype=np.float32);hi=np.full((len(all_ids),3),-np.inf,dtype=np.float32)
   np.minimum.at(lo,leaf_index,local);np.maximum.at(hi,leaf_index,local)
   blocked|=np.all(hi>=bounds[0],axis=1)&np.all(lo<=bounds[1],axis=1)
  affected=all_ids[blocked&selected]
  if not len(affected):break
  limited.update(affected.tolist());mask=np.isin(vertex_ids,affected)
  result[mask]=bases[mask]+delta[mask]*(1+(scale-1)*fraction)
 return result,len(limited)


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
 if int(ob.get('v7_detail_tier',ob.get('v6_detail_tier',0)))>{'mobile':0,'standard':1,'high':2,'ultra':3}[quality]:return False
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
 groups={};counts={'included_sources':0,'omitted_sources':0,'retained_leaves':0,'botanical_groups':0,'minimum_leaves_per_group':999999,'detail_tier_included':{},'house_clearance_limited_leaf_growth':0,'single_shoot_sources_batched':0,'single_shoot_leaf_batches':0,'original_and_full_patch_leaf_batches':0}
 q=QUALITY[quality]
 for ob in sources:
  cols={c.name for c in ob.users_collection};zone,kind=category(ob,cols)
  if not include_source(ob,kind,quality):counts['omitted_sources']+=1;continue
  data=extract_mesh(ob,depsgraph,cache)
  if not len(data['tri']):continue
  tri=data['tri'];co=data['co'];mi=data['mi'];sm=data['smooth'];uv=data['uv'];normals=data['corner_normals']
  if data['leaf_ids'] is not None:
   keep,coverage=coverage_selection(data,quality)
   tri=tri[keep];mi=mi[keep];sm=sm[keep]
   if uv is not None:uv=uv[keep]
   if normals is not None:normals=normals[keep]
   counts['retained_leaves']+=len(np.unique(data['leaf_ids'][keep]))
   counts['botanical_groups']+=len(coverage)
   if coverage:counts['minimum_leaves_per_group']=min(counts['minimum_leaves_per_group'],min(x[1] for x in coverage))
   if data['leaf_bases'] is not None:
    co,limited=clearance_scaled_leaves(ob,data,q['leaf_scale'],depsgraph,np.unique(data['leaf_ids'][keep]))
    counts['house_clearance_limited_leaf_growth']+=limited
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
  if uv is not None:uv=uv[valid]
  if normals is not None:
   normals=normals[valid]@np.linalg.inv(matrix[:3,:3])
   normals/=np.maximum(np.linalg.norm(normals,axis=2,keepdims=True),1e-12)
  if not len(tri):continue
  if uv is None or kind!='foliage':
   mat_kinds=np.array([palette_kind(data['material_names'][int(m)],1,quality) for m in mi],dtype=object)
   uv=projected_uv(world,tri,kind,mat_kinds)
  if data['generated_xz_uv'] is not None:
   portrait_faces=np.array([portrait_index(data['material_names'][int(m)]) is not None for m in mi],dtype=bool)
   uv[portrait_faces]=data['generated_xz_uv'][tri[portrait_faces]]
  used,inv=np.unique(tri.reshape(-1),return_inverse=True);world=world[used];tri=inv.reshape(-1,3)
  key=batch_key(ob,zone,kind)
  group=groups.setdefault(key,{'co':[],'tri':[],'mi':[],'smooth':[],'uv':[],'normals':[],'materials':[],'source_names':[],'offset':0,'kind':kind,'zone':zone,'key':key})
  mat_off=len(group['materials'])
  group['materials']+=list(zip(data['material_names'],data['colors'].tolist()))
  group['co'].append(world);group['tri'].append(tri+group['offset']);group['mi'].append(mi+mat_off);group['smooth'].append(sm);group['uv'].append(uv)
  if normals is not None:group['normals'].append(normals)
  group['offset']+=len(world);group['source_names'].append(ob.name);counts['included_sources']+=1
  if kind=='foliage' and ob.name in single_shoot_batch_map():counts['single_shoot_sources_batched']+=1
  detail=str(int(ob.get('v7_detail_tier',ob.get('v6_detail_tier',0))));counts['detail_tier_included'][detail]=counts['detail_tier_included'].get(detail,0)+1
 counts['single_shoot_leaf_batches']=sum(key[1]=='foliage' and str(key[2]).startswith('SingleShoots__') for key in groups)
 counts['original_and_full_patch_leaf_batches']=sum(key[1]=='foliage' and not str(key[2]).startswith('SingleShoots__') for key in groups)
 return groups,counts

def reduction(kind,quality):
 q=QUALITY[quality]['ratio']
 if quality=='ultra':return 1.
 if kind=='foliage':return 1. # Whole leaves were selected; never collapse their shells.
 if kind=='portrait':return 1. # Preserve the four tiny canvas surfaces and affine UVs at every tier.
 if kind=='ground':return {'mobile':.07,'standard':.18,'high':.48}[quality]
 if kind=='road':return {'mobile':.32,'standard':.55,'high':.82}[quality]
 if kind=='field':return {'mobile':.34,'standard':.6,'high':.8}[quality]
 if kind=='entry':return {'mobile':.42,'standard':.65,'high':.85}[quality]
 if kind=='interior':return {'mobile':.38,'standard':.62,'high':.84}[quality]
 if kind=='vegetation':return q*.74
 if kind=='grass':return max(.08,q*.7)
 return q

def reduce_group(group,quality,temp_scene):
 vs=np.concatenate(group['co']);tri=np.concatenate(group['tri']);mi=np.concatenate(group['mi']);smooth=np.concatenate(group['smooth'])
 me=bpy.data.meshes.new('V7_Runtime_Reduction');me.from_pydata(vs.tolist(),[],tri.tolist());me.update()
 # Keeping source material slots makes decimation preserve color boundaries.
 material_cache={}
 for index,(name,color) in enumerate(group['materials']):
  material=material_cache.get(name)
  if material is None:
   material=bpy.data.materials.get(name)
   if material is None:
    material=bpy.data.materials.new('V7_Runtime_Temporary_'+name);material.diffuse_color=color
   material_cache[name]=material
  me.materials.append(material)
 me.polygons.foreach_set('material_index',mi);me.polygons.foreach_set('use_smooth',smooth)
 uv_layer=me.uv_layers.new(name='V7_RuntimeUV');uv_layer.data.foreach_set('uv',np.concatenate(group['uv']).reshape(-1))
 if group['kind']=='foliage' and group['normals']:
  # Preserve the actual evaluated V5 source corner normals, including the
  # added lower copies. No V6 thin-blade normal reshaping is applied.
  me.normals_split_custom_set(np.concatenate(group['normals']).reshape(-1,3).tolist())
 ob=bpy.data.objects.new('V7_Runtime_Temporary',me);temp_scene.collection.objects.link(ob)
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
 uvs=np.empty(len(out.loops)*2,dtype=np.float32);out.uv_layers.active.data.foreach_get('uv',uvs)
 corner_uvs=uvs.reshape(-1,2)[loops.reshape(-1)]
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
 colors=np.clip(base[:,:3] if group['kind']=='foliage' else base[:,:3]*(painted*shade)[:,None],0,1)
 # The portrait PNG already contains its full authored colour. White vertex
 # colour and white baseColorFactor prevent a second background-colour tint.
 portrait_faces=np.array([portrait_index(group['materials'][int(m)][0]) is not None for m in mids],dtype=bool)
 colors[np.repeat(portrait_faces,3)]=1.
 rgba=np.concatenate([colors,np.ones((len(colors),1),dtype=np.float32)],axis=1)
 pos_yup=corner_positions@TRANSFORM.T;normal_yup=normals@TRANSFORM.T
 kinds=np.array([material_key(group['materials'][int(m)][0],group['materials'][int(m)][1][3],quality) for m in mids],dtype=object)
 result={'name':'V7_'+group['zone']+'_'+group['kind']+'_'+str(group['key'][2]),'zone':group['zone'],'kind':group['kind'],
         'source_objects':len(group['source_names']),'source_triangles':int(len(tri)),
         'positions':pos_yup,'normals':normal_yup,'colors':np.rint(rgba*255).astype(np.uint8),'palette_kinds':kinds,'uvs':corner_uvs,
         'bounds':[pos_yup.min(axis=0).tolist(),pos_yup.max(axis=0).tolist()]}
 ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me)
 return result

class GLBWriter:
 def __init__(self,quality='standard'):
  self.quality=quality;self.texture_cache={};self.bin=bytearray();self.doc={'asset':{'version':'2.0','generator':'SkyTree V7 native geometry production'},'scene':0,'scenes':[{'nodes':[]}],
   'nodes':[],'meshes':[],'materials':[],'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497},{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'buffers':[{'byteLength':0}],'bufferViews':[],'accessors':[]};self.mats={};self.triangles=0;self.vertices=0;self.draws=0
 def array(self,array,component,kind,target,normalized=False,minmax=False):
  while len(self.bin)%4:self.bin.append(0)
  a=np.ascontiguousarray(array);start=len(self.bin);self.bin.extend(a.tobytes())
  view=len(self.doc['bufferViews']);self.doc['bufferViews'].append({'buffer':0,'byteOffset':start,'byteLength':a.nbytes,'target':target})
  acc={'bufferView':view,'componentType':component,'count':int(len(a)),'type':kind}
  if normalized:acc['normalized']=True
  if minmax:acc.update({'min':a.min(axis=0).tolist(),'max':a.max(axis=0).tolist()})
  index=len(self.doc['accessors']);self.doc['accessors'].append(acc);return index
 def texture(self,kind):
  if kind in self.texture_cache:return self.texture_cache[kind]
  portrait=kind.startswith('portrait_')
  size=(PORTRAIT_TEXTURE_SIZES if portrait else TEXTURE_SIZES)[self.quality];data=texture_bytes(kind,size)
  path=ROOT/'textures'/'runtime_v7'/self.quality/(kind+'.png');path.parent.mkdir(parents=True,exist_ok=True)
  if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)
  while len(self.bin)%4:self.bin.append(0)
  start=len(self.bin);self.bin.extend(data)
  view=len(self.doc['bufferViews']);self.doc['bufferViews'].append({'buffer':0,'byteOffset':start,'byteLength':len(data)})
  image=len(self.doc['images']);self.doc['images'].append({'name':'V7_Authored_'+kind,'bufferView':view,'mimeType':'image/png','extras':{'width':size,'height':size,'purpose':'native_procedural_portrait' if portrait else 'surface_modulation'}})
  index=len(self.doc['textures']);self.doc['textures'].append({'source':image,'sampler':1 if portrait else 0})
  self.texture_cache[kind]=index;return index
 def material(self,kind,main_tree_leaf=False):
  material_id=(kind,bool(main_tree_leaf))
  if material_id in self.mats:return self.mats[material_id]
  texture_kind=kind.split('__r')[0];portrait=texture_kind.startswith('portrait_')
  base='paper' if portrait else texture_kind;desc=FAMILIES[base]
  roughness=int(kind.split('__r')[1])/20 if '__r' in kind else desc['roughness']
  if portrait:
   source=bpy.data.materials.get('V7I_Portrait_'+texture_kind.split('_')[1])
   bsdf=next((n for n in source.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if source and source.use_nodes else None
   roughness=float(bsdf.inputs['Roughness'].default_value) if bsdf else .88
  m={'name':'V7_Surface_'+kind+('_MainCrown' if main_tree_leaf else ''),'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'roughnessFactor':roughness,'metallicFactor':desc['metallic']},
     'doubleSided':False,'extras':{'material_family':base,'surface_code':desc['code'],'main_tree_leaf':bool(main_tree_leaf),'authored_by':'SkyTree project','texture_source':'Original procedural material-scale surface modulation','roughness_note':'Authored material midpoint quantized to 0.05, or family fallback; not a full procedural-node bake.'}}
  if portrait:
   m['pbrMetallicRoughness']['baseColorTexture']={'index':self.texture(texture_kind),'texCoord':0}
   m['extras'].update(texture_source='The exact first-party native ellipse/palette recipe in rebuild_interior_v7._portrait_material, rasterized in linear colour then encoded sRGB.',texture_role='native_color_art',source_material='V7I_Portrait_'+texture_kind.split('_')[1],uv_mapping='Original object-local mesh bounds: (Generated X, 1 - Generated Z); clamp-to-edge.',roughness_note='The original portrait Principled roughness is preserved without family quantization.')
  elif base in TEXTURED:
   m['pbrMetallicRoughness']['baseColorTexture']={'index':self.texture(base),'texCoord':0}
  if base=='glass':m.update({'alphaMode':'BLEND','doubleSided':True});m['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,.24]
  if base=='light':m['emissiveFactor']=[.85,.50,.18]
  i=len(self.doc['materials']);self.doc['materials'].append(m);self.mats[material_id]=i;return i
 def add(self,g):
  primitives=[]
  for kind in sorted(set(g['palette_kinds'])):
   faces=np.flatnonzero(g['palette_kinds']==kind);corners=(faces[:,None]*3+np.arange(3)).reshape(-1)
   p=g['positions'][corners].astype('<f4');n=g['normals'][corners].astype('<f4');c=g['colors'][corners];uv=g['uvs'][corners].astype('<f4')
   # Exact vertex deduplication preserves split normals and painted colors.
   packed=np.empty(len(p),dtype=[('p','<f4',3),('n','<f4',3),('c','u1',4),('uv','<f4',2)]);packed['p']=p;packed['n']=n;packed['c']=c;packed['uv']=uv
   unique,inv=np.unique(packed,return_inverse=True)
   idx=inv.astype('<u2' if len(unique)<=65535 else '<u4');component=5123 if idx.dtype.itemsize==2 else 5125
   attrs={'POSITION':self.array(unique['p'],5126,'VEC3',34962,minmax=True),'NORMAL':self.array(unique['n'],5126,'VEC3',34962),
          'COLOR_0':self.array(unique['c'],5121,'VEC4',34962,normalized=True),'TEXCOORD_0':self.array(unique['uv'],5126,'VEC2',34962)}
   primitives.append({'attributes':attrs,'indices':self.array(idx,component,'SCALAR',34963),'material':self.material(kind,g['kind']=='foliage'),'mode':4})
   self.triangles+=len(idx)//3;self.vertices+=len(unique);self.draws+=1
  mesh=len(self.doc['meshes']);self.doc['meshes'].append({'name':g['name'],'primitives':primitives})
  node=len(self.doc['nodes']);self.doc['nodes'].append({'name':g['name'],'mesh':mesh,'extras':{'zone':g['zone'],'kind':g['kind'],
   'foliage':g['kind'] in ('foliage','grass'),'main_tree_leaf':g['kind']=='foliage','bounds':g['bounds'],'source_objects':g['source_objects']}});self.doc['scenes'][0]['nodes'].append(node)
 def write(self,path):
  path.parent.mkdir(parents=True,exist_ok=True)
  self.doc['buffers'][0]['byteLength']=len(self.bin)
  js=json.dumps(self.doc,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*((-len(js))%4)
  bb=bytes(self.bin);bb+=b'\0'*((-len(bb))%4)
  total=12+8+len(js)+8+len(bb)
  with path.open('wb') as f:f.write(struct.pack('<4sII',b'glTF',2,total));f.write(struct.pack('<I4s',len(js),b'JSON'));f.write(js);f.write(struct.pack('<I4s',len(bb),b'BIN\0'));f.write(bb)
  return {'bytes':path.stat().st_size,'triangles':int(self.triangles),'vertices':int(self.vertices),'draw_primitives':int(self.draws),'mesh_nodes':len(self.doc['nodes']),'material_families':[self.doc['materials'][i]['extras']['material_family'] for i in range(len(self.doc['materials']))],'main_tree_leaf_materials':sum(bool(m.get('extras',{}).get('main_tree_leaf')) for m in self.doc['materials']),'embedded_textures':len(self.doc['images']),'texture_resolution':TEXTURE_SIZES[self.quality],
          'embedded_portrait_textures':sum(image.get('extras',{}).get('purpose')=='native_procedural_portrait' for image in self.doc['images']),'portrait_texture_resolution':PORTRAIT_TEXTURE_SIZES[self.quality],
          'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def runtime_lighting(scene):
 priorities={'Interior_Ceiling_Light':0,'Interior_Window_Fill':1,'V7_Window_Soft_Daylight':2,'V7_TV_Ceiling_Light':0,'V7_TV_Window_Fill':1}
 lights=[]
 for obj in sorted((o for o in scene.objects if o.type=='LIGHT' and (o.get('v7_runtime_light') or o.get('v6_runtime_light'))),key=lambda o:priorities.get(o.name,99)):
  position=np.array(obj.matrix_world.translation,dtype=np.float32)@TRANSFORM.T
  energy=float(obj.data.energy)
  lights.append({'source_object':obj.name,'source_type':obj.data.type,'position':position.tolist(),'color':list(obj.data.color),
                 'intensity':round(min(2.2,max(.1,energy/145.)),4),'native_energy_watts':energy})
 return {'lights':lights[:4],'quality_limits':{'mobile':1,'standard':2,'high':4,'ultra':4},
         'scope':'Project-selected native fixture locations approximated as local unshadowed point fill in the web interior only. Not area-light or indirect-light equivalence.',
         'spatial_scope':'Interior material draws inside radius 3.85 m and heights 0.45–4.7 m; exterior facade material draws are excluded.'}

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
 (ROOT/'reports/v7').mkdir(parents=True,exist_ok=True);(ROOT/'runtime').mkdir(exist_ok=True)
 baseline_path=ROOT/'reports/v7/baseline_runtime_v5.json'
 if not baseline_path.exists():baseline_path.write_text(json.dumps(baseline(ROOT.parents[1]/'skytree_v5/package/exports/SkyTree_Base.glb'),indent=2)+'\n')
 sources=source_list(scene);cache={};depsgraph=bpy.context.evaluated_depsgraph_get();source_scene=scene
 manifest={'version':'V7','units':'meters','up_axis':'Y','coordinate_transform':'Blender (x,y,z) -> glTF (x,z,-y)',
  'default_quality':{'mobile':'mobile','desktop':'standard'},'qualities':{},'native_file':'SkyTree_Master.blend',
  'performance_claim':'All counts are actual produced asset counts. Target FPS and pixel budgets are settings, not device benchmarks.',
  'runtime_lighting':runtime_lighting(scene),
  'runtime_scope':'Four actual geometry and prop-detail tiers. Original V5 leaf topology, palette and evaluated normals with copied lower cover; local golden main-crown transition, shared navigation, lazy zones. Blender remains the full weather/season/editable environment version.',
  'golden_crown':{'default_mix':0.,'transition_seconds':3.,'material_flag':'extras.main_tree_leaf','scope':'Only main-tree leaf primitives, including added lower cover, interpolate to gold with restrained emission. Nearby exterior surfaces receive an analytical warm fill; it is not ray-traced indirect lighting, a night preset, or verified film appearance.'}}
 batching={'source_report':'reports/v7/canopy_v7.json','method':'Only exact_single_short_shoot_subset=true rows map V7_LowerLeaves_35+ to placement_basis.source_primary plus layer. Original V5 and complete added patches keep their existing crown-index batches.','report_eligible_single_shoot_objects':len(single_shoot_batch_map()),'report_branch_layer_groups':len(set(single_shoot_batch_map().values())),'missing_report_policy':'Keep the previous per-object/crown-index batching.','leaf_selection_geometry_and_normals_changed':False,'statistics_note':'Per-quality actual batched source and group counts are recorded after geometry selection; GLB primitive counts remain distinct from measured browser draw calls.'}
 manifest['foliage_batching']=batching
 report={'version':'V7','foliage_batching':batching,'source_master_sha256':hashlib.sha256((ROOT/'SkyTree_Master.blend').read_bytes()).hexdigest(),'source_frame':1,'golden_crown':manifest['golden_crown'],'runtime_lighting':manifest['runtime_lighting'],'material_implementation':{'families':FAMILIES,'texture_resolution_by_tier':TEXTURE_SIZES,'portrait_implementation':{'source_recipe':'scripts/v7/rebuild_interior_v7.py:_portrait_material','source_materials':['V7I_Portrait_%02d'%i for i in range(4)],'texture_resolution_by_tier':PORTRAIT_TEXTURE_SIZES,'palette_space':'Original native linear colours rasterized then encoded sRGB','uv':'(Generated X, 1-Generated Z), normalized by each original local mesh bounding box','geometry':'All four tiny canvas meshes preserved without decimation in every tier','tint':'White baseColorFactor and vertex colour; portrait colours are carried once by the texture','sampling':'Deterministic 2x2 subpixel integration, clamp-to-edge and mipmap filtering','paper_roughness':'Read exact native portrait Principled roughness, without family binning'},'provenance':'Original procedural texture tiles embedded in GLB and saved in textures/runtime_v7; no external runtime dependencies.','limitations':'Most surfaces use projected modulation and family PBR factors, not a full bake of every Blender node. The four schematic portrait canvases are an explicit exception: their complete native ellipse/palette recipe is retained.'},'blender_version':bpy.app.version_string,'qualities':{},'baseline_v5':json.loads(baseline_path.read_text())}
 for quality,q in QUALITY.items():
  t=time.monotonic();bpy.context.window.scene=source_scene;source_scene.frame_set(1);bpy.context.view_layer.update();depsgraph=bpy.context.evaluated_depsgraph_get()
  raw,counts=build_raw_groups(sources,cache,quality,depsgraph)
  temp=bpy.data.scenes.new('V7_Temporary_Runtime_'+quality);bpy.context.window.scene=temp
  groups=[]
  for i,g in enumerate(raw.values()):
   groups.append(reduce_group(g,quality,temp))
   if i%25==0:print('V7_RUNTIME_GROUP',quality,i,len(raw),flush=True)
  del raw;gc.collect()
  crowns=[g for g in groups if g['kind']=='foliage'];crown_lo=np.min([g['bounds'][0] for g in crowns],axis=0);crown_hi=np.max([g['bounds'][1] for g in crowns],axis=0)
  crown_center=((crown_lo+crown_hi)*.5).tolist();crown_radius=float(max(crown_hi[0]-crown_lo[0],crown_hi[2]-crown_lo[2])*.5)
  profile={'golden_crown_volume':{'center':crown_center,'radius':crown_radius},'label':q['label'],'pixel_cap':q['pixels'],'target_fps':q['target_fps'],'zones':{},'complete_glb':'/exports/SkyTree_'+quality.capitalize()+'.glb'}
  for zone in ('core','interior','courtyard','distant'):
   writer=GLBWriter(quality);zg=[g for g in groups if g['zone']==zone]
   for g in zg:writer.add(g)
   path=ROOT/'runtime'/quality/(zone+'.glb');stats=writer.write(path)
   bounds=[np.min([g['bounds'][0] for g in zg],axis=0).tolist(),np.max([g['bounds'][1] for g in zg],axis=0).tolist()] if zg else [[0,0,0],[0,0,0]]
   profile['zones'][zone]={'url':'/runtime/'+quality+'/'+zone+'.glb',**stats,'bounds':bounds}
   del writer
  writer=GLBWriter(quality)
  for g in groups:writer.add(g)
  path=ROOT/'exports'/('SkyTree_'+quality.capitalize()+'.glb');full=writer.write(path)
  profile['total_bytes']=sum(x['bytes'] for x in profile['zones'].values());profile['total_triangles']=full['triangles'];profile['total_draw_primitives']=full['draw_primitives']
  profile['triangles_by_kind']={kind:sum(len(g['positions'])//3 for g in groups if g['kind']==kind) for kind in sorted({g['kind'] for g in groups})}
  profile['whole_model']=full;profile['leaf_instances']=counts['retained_leaves'];profile['leaf_coverage']={'method':'Balanced whole-V5-leaf retention per botanical group; higher lower-collar minimum; limited lower-tier growth around original leaf bases.','retained_fraction':q['leaf_keep'],'leaf_scale':q['leaf_scale'],'groups':counts['botanical_groups'],'minimum_leaves_per_group':counts['minimum_leaves_per_group'],'closed_blade_triangles':12,'topology_note':'Every selected whole leaf keeps the V5 closed topology, source UVs and original evaluated corner normals. Mobile reduces complete leaves per group; it does not cut the V5 blade silhouette.'};profile['detail_tier']={'mobile':0,'standard':1,'high':2,'ultra':3}[quality];profile['surface_texture_resolution']=TEXTURE_SIZES[quality]
  profile['foliage_batching']={key:counts[key] for key in ('single_shoot_sources_batched','single_shoot_leaf_batches','original_and_full_patch_leaf_batches')}
  manifest['qualities'][quality]=profile;report['qualities'][quality]={'source_selection':counts,'whole_model':full,'zones':profile['zones'],'triangles_by_kind':profile['triangles_by_kind'],'leaf_coverage':profile['leaf_coverage'],'leaf_instances':profile['leaf_instances'],'detail_tier':profile['detail_tier'],'foliage_batching':profile['foliage_batching'],'production_seconds':round(time.monotonic()-t,3)}
  print('V7_RUNTIME_EXPORTED',quality,json.dumps({'triangles':full['triangles'],'bytes':full['bytes'],'nodes':full['mesh_nodes'],'leaves':counts['retained_leaves']}),flush=True)
  del writer,groups;bpy.context.window.scene=source_scene;bpy.data.scenes.remove(temp);gc.collect()
 import shutil
 shutil.copy2(ROOT/'exports/SkyTree_Standard.glb',ROOT/'exports/SkyTree_Base.glb')
 nav_path=ROOT/'runtime/navigation.json'
 if nav_path.exists():manifest['navigation']=json.loads(nav_path.read_text())
 else:manifest['navigation']={'enabled':False,'reason':'Navigation production has not been merged yet.'}
 (ROOT/'runtime/runtime_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+'\n')
 report['production_seconds']=round(time.monotonic()-started,3);report['native_master_modified']=False
 (ROOT/'reports/v7/runtime_asset_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 implementation_path=ROOT/'reports/v7/viewer_implementation.json'
 if implementation_path.is_file():
  implementation=json.loads(implementation_path.read_text());implementation.update(status='source_and_actual_runtime_assets_produced',actual_geometry_generated_by_this_step=True,runtime_report='reports/v7/runtime_asset_report.json',runtime_manifest_sha256=hashlib.sha256((ROOT/'runtime/runtime_manifest.json').read_bytes()).hexdigest())
  implementation_path.write_text(json.dumps(implementation,ensure_ascii=False,indent=2)+'\n')
 print('V7_RUNTIME_COMPLETE',report['production_seconds'],flush=True)

if __name__=='__main__':main()
