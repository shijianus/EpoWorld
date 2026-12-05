"""Ground the existing special fixtures in actual wood after crown redesign.

The film cue remains unverified. These supports and the gentle daylight fill
are authored project extensions. Lamp emission and real-light drivers remain.
"""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def apply(bpy, root=None):
 scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get()
 wood=[o for o in scene.objects if o.type=='MESH' and (o.name=='SkyTree_MainTrunk_Hollow' or o.name.startswith(('V5_CrownBranches_','V5_CrownSupport_','V5_PrimaryTip_')))]
 verts=[];faces=[];owners=[]
 for ob in wood:
  ev=ob.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();offset=len(verts)
  verts.extend(ev.matrix_world@v.co for v in me.vertices)
  faces.extend(tuple(offset+i for i in t.vertices) for t in me.loop_triangles)
  owners.extend([ob]*len(me.loop_triangles));ev.to_mesh_clear()
 tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
 special=bpy.data.collections['SPECIAL_LIGHTS'];brass=bpy.data.materials.get('SPECIAL_Lamp_Brass');rows=[]
 if brass is None:
  brass=bpy.data.materials.new('SPECIAL_Lamp_Brass');brass.use_nodes=True;brass.diffuse_color=(.19,.10,.035,1)
  bsdf=brass.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=brass.diffuse_color
  bsdf.inputs['Metallic'].default_value=.65;bsdf.inputs['Roughness'].default_value=.40
 for lamp in sorted([o for o in special.objects if o.name.startswith('SPECIAL_Lamp_') and o.type=='MESH'],key=lambda o:o.name):
  old=lamp.matrix_world.translation.copy();hit,normal,index,distance=tree.find_nearest(old)
  if hit is None:continue
  underside,n2,i2,d2=tree.ray_cast(hit-Vector((0,0,3.5)),Vector((0,0,1)),4.)
  if underside is not None and (underside-hit).length<1.8:hit,normal,index=underside,n2,i2
  anchor=hit+normal*.035
  # For vertical surfaces point out of the wood before letting the hanger fall.
  horizontal=Vector((normal.x,normal.y,0))
  if horizontal.length>.001:horizontal.normalize()
  anchor+=horizontal*.10
  center=anchor-Vector((0,0,.33));world=lamp.matrix_world.copy();world.translation=center
  parent=owners[index];lamp.parent=parent;lamp.matrix_world=world
  lamp['v5_actual_support']=parent.name
  lamp['v5_placement_note']='Hanging from the actual regenerated wood; original special state remains a labelled story-cue reconstruction.'
  tag=lamp.name.removeprefix('SPECIAL_Lamp_')
  point=bpy.data.objects.get('SPECIAL_Crown_Light_'+tag)
  if point:
   lm=point.matrix_world.copy();lm.translation=center-Vector((0,0,.05));point.parent=parent;point.matrix_world=lm
  end=center+Vector((0,0,.145));axis=(end-anchor).normalized();u=axis.cross(Vector((0,1,0)))
  if u.length<.01:u=axis.cross(Vector((1,0,0)))
  u.normalize();v=axis.cross(u);vv=[]
  for p in (anchor,end):
   for k in range(6):vv.append(p+(u*math.cos(k*math.tau/6)+v*math.sin(k*math.tau/6))*.014)
  ff=[(k,(k+1)%6,(k+1)%6+6,k+6) for k in range(6)]+[tuple(reversed(range(6))),tuple(range(6,12))]
  me=bpy.data.meshes.new('V5_Lamp_Hanger_'+tag);me.from_pydata(vv,[],ff);me.materials.append(brass);me.update()
  ob=bpy.data.objects.new(me.name,me);special.objects.link(ob);world=ob.matrix_world.copy();ob.parent=parent;ob.matrix_world=world
  rows.append({'lamp':lamp.name,'support':parent.name,'previous_position':list(old),'position':list(center),'actual_anchor':list(anchor),'synchronized_point_light':point.name if point else None})
 # One low energy broad daylight fill helps the actual house recesses read in
 # Eevee. It follows time/cloud controls; it is not advertised as indirect GI.
 data=bpy.data.lights.new('V5_Daylight_Readability_Fill','SUN');data.energy=.35;data.color=(.79,.88,1.);data.angle=.45
 fill=bpy.data.objects.new(data.name,data);bpy.data.collections['ENV_SKY_WEATHER'].objects.link(fill)
 fill.rotation_euler=(math.radians(58),math.radians(-22),math.radians(-32))
 driver=data.driver_add('energy').driver
 for name,prop in [('t','time_of_day'),('c','cloud_amount')]:
  var=driver.variables.new();var.name=name;var.type='SINGLE_PROP';var.targets[0].id=bpy.data.objects['ENV_Control'];var.targets[0].data_path='["'+prop+'"]'
 driver.expression='.42*max(0,sin((t-6)*.2617993878))*(1-.4*c)'
 fill['v5_semantics']='Low energy art-directed daylight fill; actual direct light, not a baked-GI claim.'
 bpy.context.view_layer.update()
 return {'version':'V5','status':'applied','existing_lamps_relocated':len(rows),'new_hangers':len(rows),
  'real_lights_follow_existing_animation':True,'lamp_placements':rows,'daylight_fill':fill.name,
  'special_state_evidence':'依据剧情线索重建，具体灯光细节待原片核验。',
  'design_extension':'Hanging fixture supports and gentle daylight readability fill are original project design.'}
