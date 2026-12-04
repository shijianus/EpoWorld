"""V7: retain actual V5 leaves; extend their cover down to the trunk; golden tree.

Apply to the actual saved V5 Master, not V6's differently shaped foliage.
The existing V5 leaf geometry, shape keys, smooth normals, base palettes and
upper canopy are preserved. New leaves are subsets/copies of the actual V5
leaf/shoot geometry, uniformly scaled and rotated as complete leafy branches.
No V6 blade, midrib, thin-leaf normal or palette recipe is used.

All main-tree leaf shaders share a native transition to a warm golden state.
Dedicated synchronized area lights illuminate trunk, houses and ground. The
original small fixtures remain secondary accents. This full golden crown is
the user's authorised design, not a verified film-frame reconstruction.

Call apply(bpy, package_root). The caller saves, renders and exports.
"""
from array import array
from pathlib import Path
import math

from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


VERSION='V7_V5_Leaf_Canopy_And_Gold_C_Surface_Shoots'
RANK_ORDER=(6,0,13,3,10,1,12,4,9,2,11,5,8,7)
SPECIAL_NOTICE='依使用者指定的全冠金色發光重建，具體原片幀與點亮節奏待核驗。'


def _round(v):return [round(float(x),6) for x in v]


def _driver(owner,prop,expression,env,variables,index=None):
    fc=owner.driver_add(prop) if index is None else owner.driver_add(prop,index)
    drv=fc.driver;drv.type='SCRIPTED'
    while drv.variables:drv.variables.remove(drv.variables[0])
    for name,key in variables.items():
        var=drv.variables.new();var.name=name;var.type='SINGLE_PROP'
        var.targets[0].id=env;var.targets[0].data_path='["%s"]'%key
    drv.expression=expression


def _copy_driver(source,target,prop):
    fc=target.driver_add(prop);dst=fc.driver;dst.type=source.type
    for variable in source.variables:
        new=dst.variables.new();new.name=variable.name;new.type=variable.type
        for a,b in zip(new.targets,variable.targets):
            if b.id:a.id=b.id
            if b.data_path:a.data_path=b.data_path
            if variable.type=='TRANSFORMS':
                a.transform_type=b.transform_type;a.transform_space=b.transform_space
                if b.bone_target:a.bone_target=b.bone_target
    dst.expression=source.expression


def _vectors(items):
    values=array('f',[0])*(len(items)*3);items.foreach_get('co',values)
    return [Vector(values[i:i+3]) for i in range(0,len(values),3)]


def _mesh(bpy,name,vertices,faces,col,materials,indices=None,parent=None,smooth=None):
    me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(vertices,[],faces);me.update()
    for mat in materials:me.materials.append(mat)
    for i,p in enumerate(me.polygons):
        p.use_smooth=True if smooth is None else smooth[i]
        if indices is not None:p.material_index=indices[i]
    ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.parent=parent
    ob['v7_generated']=True;ob['made_for_project']='Actual V5 prototype geometry reused in V7 original branch extensions'
    return ob


def _tube(vs,fs,points,radii,sides=8):
    off=len(vs);previous=None
    for i,point in enumerate(points):
        axis=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        if previous is None:u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.94 else Vector((1,0,0)))
        else:
            u=previous-axis*previous.dot(axis)
            if u.length<.01:u=axis.cross(Vector((0,1,0)))
        u.normalize();v=axis.cross(u);previous=u
        for j in range(sides):
            a=math.tau*j/sides;vs.append(tuple(point+radii[i]*(u*math.cos(a)+v*math.sin(a))))
    for i in range(len(points)-1):
        for j in range(sides):
            a=off+i*sides+j;b=off+i*sides+(j+1)%sides;fs.append((a,b,b+sides,a+sides))
    fs.extend((tuple(off+j for j in reversed(range(sides))),tuple(off+(len(points)-1)*sides+j for j in range(sides))))


def _evaluated_geometry(bpy,objects):
    deps=bpy.context.evaluated_depsgraph_get();vertices=[];faces=[];names=[]
    for ob in objects:
        if ob.type not in ('MESH','CURVE'):continue
        ev=ob.evaluated_get(deps);me=ev.to_mesh();off=len(vertices)
        if me:
            vertices.extend(ev.matrix_world@v.co for v in me.vertices)
            faces.extend(tuple(off+i for i in face.vertices) for face in me.polygons)
            names.append(ob.name)
        ev.to_mesh_clear()
    return vertices,faces,names


def _architecture_clearance(bpy):
    """Derive fit volumes from actual transformed V5 house geometry.

    These are new-leaf placement exclusions, not old nominal axis boxes and
    not a claim of a whole-scene collision controller. All house surfaces are
    also queried through their evaluated triangle geometry near new branches.
    """
    col=bpy.data.collections['TREEHOUSE'];all_objects=list(col.all_objects)
    verts,faces,names=_evaluated_geometry(bpy,all_objects)
    bvh=BVHTree.FromPolygons(verts,faces)
    volumes=[]
    for index in range(4):
        root=bpy.data.objects.get('Treehouse_Bay_%02d'%index)
        if root is None:continue
        def descendant(ob):
            p=ob.parent
            while p:
                if p==root:return True
                p=p.parent
            return False
        parts=[ob for ob in all_objects if descendant(ob) and ob.type in ('MESH','CURVE') and not any(s in ob.name for s in ('Brace','TreePin','BearingPlate','AnchorBolt','Joist','MainBeam'))]
        world,_,part_names=_evaluated_geometry(bpy,parts)
        if not world:continue
        inv=root.matrix_world.inverted();local=[inv@v for v in world]
        lo=Vector(tuple(min(v[i] for v in local) for i in range(3)));hi=Vector(tuple(max(v[i] for v in local) for i in range(3)))
        padded_lo=lo-Vector((.42,.95,.35));padded_hi=hi+Vector((.42,.42,.48))
        volumes.append({'name':root.name,'inverse':inv,'matrix':root.matrix_world.copy(),'raw_bounds':[lo,hi],
                        'bounds':[padded_lo,padded_hi],'geometry_objects':part_names})
    # Main-door approach is based on actual entrance parts, evaluated in world
    # space. Low foliage starts well above it, but the construction reserves it.
    entry=[ob for ob in all_objects if ob.name.startswith(('Entrance_','Door_','Entry_'))]
    entry_points,_,entry_names=_evaluated_geometry(bpy,entry)
    if entry_points:
        lo=Vector(tuple(min(v[i] for v in entry_points) for i in range(3)));hi=Vector(tuple(max(v[i] for v in entry_points) for i in range(3)))
        volumes.append({'name':'actual_ground_entry','inverse':Matrix.Identity(4),'matrix':Matrix.Identity(4),
                        'raw_bounds':[lo,hi],'bounds':[lo-Vector((.45,.65,.1)),hi+Vector((.45,.45,.65))],
                        'geometry_objects':entry_names})
    def blocked(points,margin=.13):
        # Conservative bounds of the actual candidate blade in each measured
        # architecture frame. Reject whole blades; never slice their geometry.
        for volume in volumes:
            local=[volume['inverse']@p for p in points];a,b=volume['bounds']
            low=[min(p[i] for p in local) for i in range(3)];high=[max(p[i] for p in local) for i in range(3)]
            if all(high[i]>=a[i] and low[i]<=b[i] for i in range(3)):return True
        for point in points:
            hit,normal,_,distance=bvh.find_nearest(point)
            if hit is not None and distance<margin:return True
        return False
    records=[{'name':v['name'],'source':'evaluated V5 architecture vertices transformed into the actual house frame',
              'raw_local_bounds_m':[_round(x) for x in v['raw_bounds']],
              'exclusion_local_bounds_m':[_round(x) for x in v['bounds']],
              'world_matrix_rows':[[float(x) for x in row] for row in v['matrix']],
              'inverse_world_matrix_rows':[[float(x) for x in row] for row in v['inverse']],
              'geometry_objects':v['geometry_objects']} for v in volumes]
    return blocked,records


def _prototype(ob,branches):
    me=ob.data;keys=me.shape_keys.key_blocks
    data={'object':ob,'branches':branches,'basis':_vectors(keys['Basis'].data),'keys':{k.name:_vectors(k.data) for k in keys},'groups':{},'leaves':{}}
    id_attr=me.attributes['v5_leaf_id'];group_attr=me.attributes['v5_leaf_group']
    for face in me.polygons:
        lid=id_attr.data[face.index].value;gid=group_attr.data[face.index].value
        leaf=data['leaves'].setdefault(lid,{'vertices':set(),'faces':[],'group':gid})
        leaf['vertices'].update(face.vertices);leaf['faces'].append(face.index)
    for lid,leaf in data['leaves'].items():
        leaf['vertices']=sorted(leaf['vertices'])
        if len(leaf['vertices'])!=8:raise RuntimeError('V7 requires the exact V5 eight-vertex leaf: '+ob.name)
        data['groups'].setdefault(leaf['group'],[]).append(lid)
    data['group_start']=min(data['groups'])
    lo=Vector(tuple(min(p[i] for p in data['basis']) for i in range(3)));hi=Vector(tuple(max(p[i] for p in data['basis']) for i in range(3)))
    data['local_bounds']=(lo,hi);data['local_centre']=(lo+hi)*.5
    data['branch_vertices']=[v.co.copy() for v in branches.data.vertices]
    data['branch_count']=(len(data['branch_vertices'])-27)//314
    if len(data['branch_vertices'])!=27+data['branch_count']*314:raise RuntimeError('Unexpected V5 crown branch topology: '+branches.name)
    return data


def _group_stem_range(prototype,gid):
    arm,shoot=divmod(gid-prototype['group_start'],10)
    start=27+arm*314+64+shoot*25
    return arm,list(range(start,start+25))


def _shoot_prototype(prototype,gid):
    """One actual V5 short stem with its fourteen unchanged closed leaves.

    This is a subset of the saved geometry, not a new leaf recipe. The stem
    root becomes the local pivot; all leaf keys and base metadata receive the
    same translation so their native seasonal/wind relationships are retained.
    """
    result=dict(prototype);_,indices=_group_stem_range(prototype,gid)
    offset=sum((prototype['branch_vertices'][i] for i in indices[:5]),Vector())/5
    lids=list(prototype['groups'][gid]);verts=sorted({v for lid in lids for v in prototype['leaves'][lid]['vertices']})
    result['groups']={gid:lids};result['leaves']={lid:prototype['leaves'][lid] for lid in lids}
    result['coordinate_offset']=offset;result['shoot_only']=True
    result['branch_vertices']=[p-offset for p in prototype['branch_vertices']]
    coords=[prototype['basis'][i]-offset for i in verts]
    lo=Vector(tuple(min(p[i] for p in coords) for i in range(3)));hi=Vector(tuple(max(p[i] for p in coords) for i in range(3)))
    result['local_bounds']=(lo,hi);result['local_centre']=(lo+hi)*.5
    return result


def _select(prototype,matrix,blocked):
    keep_leaves=[];keep_groups={};blocked_groups=0;blocked_leaves=0
    # The central leader also belongs to the copied botanical connection. A
    # clear leaf blade does not make a leader through a roof acceptable.
    shoot_only=prototype.get('shoot_only',False);offset=prototype.get('coordinate_offset',Vector())
    if not shoot_only:
        leader_points=[matrix@v for v in prototype['branch_vertices'][:27]]
        if any(blocked(leader_points[i:i+9],.10) for i in range(0,27,9)):
            return [],{}, {'blocked_shoot_groups':len(prototype['groups']),'blocked_individual_leaves':0,'leader_blocked_by_architecture':True}
    arm_allowed={}
    for arm in range(0 if shoot_only else prototype['branch_count']):
        indices=list(range(27+arm*314,27+arm*314+64))
        points=[matrix@prototype['branch_vertices'][i] for i in indices]
        # Check each physical ring and intervening centre, not a huge bounding
        # box that would falsely reject all curved branches near a house.
        arm_allowed[arm]=not any(blocked(points[i:i+8],.10) for i in range(0,len(points),8))
    for gid,lids in sorted(prototype['groups'].items()):
        arm,stem_indices=_group_stem_range(prototype,gid)
        points=[matrix@prototype['branch_vertices'][i] for i in stem_indices]
        if (not shoot_only and not arm_allowed[arm]) or any(blocked(points[i:i+5],.10) for i in range(0,25,5)):
            blocked_groups+=1;continue
        retained=[]
        for lid in sorted(lids):
            leaf=prototype['leaves'][lid];points=[matrix@(prototype['basis'][i]-offset) for i in leaf['vertices']]
            if blocked(points):blocked_leaves+=1;continue
            keep_leaves.append(lid);retained.append(lid)
        if retained:keep_groups[gid]=retained
    return keep_leaves,keep_groups,{'blocked_shoot_groups':blocked_groups,'blocked_individual_leaves':blocked_leaves,'leader_blocked_by_architecture':False}


def _copy_leaf_mesh(bpy,prototype,lids,name,collection,parent,index,role,leaf_id,group_id):
    source=prototype['object'];old=source.data
    offset=prototype.get('coordinate_offset',Vector())
    selected_vertices=sorted({v for lid in lids for v in prototype['leaves'][lid]['vertices']})
    remap={v:i for i,v in enumerate(selected_vertices)}
    selected_faces=sorted(f for lid in lids for f in prototype['leaves'][lid]['faces'])
    vertices=[tuple(prototype['basis'][i]-offset) for i in selected_vertices]
    faces=[tuple(remap[i] for i in old.polygons[f].vertices) for f in selected_faces]
    mats=[old.polygons[f].material_index for f in selected_faces];smooth=[old.polygons[f].use_smooth for f in selected_faces]
    ob=_mesh(bpy,name,vertices,faces,collection,list(old.materials),mats,parent,smooth)
    id_map={lid:leaf_id+i for i,lid in enumerate(sorted(lids))}
    source_groups=sorted({prototype['leaves'][lid]['group'] for lid in lids});group_map={g:group_id+i for i,g in enumerate(source_groups)}
    ordinal_map={}
    for gid in source_groups:
        original=sorted(prototype['groups'][gid]);rank_map={ordinal:rank for rank,ordinal in enumerate(RANK_ORDER)}
        for ordinal,lid in enumerate(original):ordinal_map[lid]=rank_map.get(ordinal,ordinal)
    source_ids=old.attributes['v5_leaf_id'];source_groups_attr=old.attributes['v5_leaf_group']
    attributes={
        'v5_leaf_id':[id_map[source_ids.data[f].value] for f in selected_faces],
        'v5_leaf_group':[group_map[source_groups_attr.data[f].value] for f in selected_faces],
        'v5_leaf_role':[role]*len(selected_faces),
        'v7_leaf_rank':[ordinal_map[source_ids.data[f].value] for f in selected_faces],
    }
    for attr_name,values in attributes.items():
        attr=ob.data.attributes.new(attr_name,'INT','FACE');attr.data.foreach_set('value',values)
    for attr_name in ('v5_leaf_center','v5_leaf_base'):
        vals=[tuple(old.attributes[attr_name].data[i].vector-offset) for i in selected_vertices]
        attr=ob.data.attributes.new(attr_name,'FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',array('f',(x for p in vals for x in p)))
    source_animation=old.shape_keys.animation_data
    for source_key in old.shape_keys.key_blocks:
        key=ob.shape_key_add(name=source_key.name,from_mix=False)
        key.data.foreach_set('co',array('f',(x for i in selected_vertices for x in (prototype['keys'][source_key.name][i]-offset))))
        key.slider_min=source_key.slider_min;key.slider_max=source_key.slider_max
        key.value=source_key.value;key.interpolation=source_key.interpolation
        if source_animation:
            path='key_blocks["'+source_key.name+'"].value'
            fc=next((fc for fc in source_animation.drivers if fc.data_path==path),None)
            if fc:_copy_driver(fc.driver,key,'value')
    ob['v5_leaf_count']=len(lids);ob['solid_leaves']=len(lids);ob['v5_crown_index']=index
    ob['v7_main_tree_leaf']=True;ob['v7_exact_leaf_prototype']=source.name
    ob['v7_prototype_rule']='Copied actual final V5 leaf coordinates, topology, material indices, smooth normals and native shape keys. Only entire branch uniform scale/rotation/translation and whole-leaf architecture exclusion.'
    ob['v7_leaf_shape_rebuilt']=False;ob['v7_lod_role']=role
    return ob,leaf_id+len(lids),group_id+len(source_groups)


def _copy_branch_subset(bpy,prototype,gids,name,collection,parent,index):
    old=prototype['branches'].data;shoot_only=prototype.get('shoot_only',False);keep=set() if shoot_only else set(range(27))
    for gid in gids:
        arm,stem=_group_stem_range(prototype,gid)
        if not shoot_only:keep.update(range(27+arm*314,27+arm*314+64))
        keep.update(stem)
    selected=sorted(keep);remap={v:i for i,v in enumerate(selected)}
    faces=[p for p in old.polygons if all(v in keep for v in p.vertices)]
    ob=_mesh(bpy,name,[tuple(prototype['branch_vertices'][i]) for i in selected],
             [tuple(remap[i] for i in p.vertices) for p in faces],collection,list(old.materials),
             [p.material_index for p in faces],parent,[p.use_smooth for p in faces])
    ob['v5_crown_index']=index;ob['v7_source_branch']=prototype['branches'].name
    return ob


def _patch_plans():
    plans=[]
    # The first actual V7 image exposed a broad ring at one level. Preserve
    # these exact V5 prototypes, but stagger their whole supported branches in
    # height and pitch so the new lower crown follows rising forks instead of
    # reading as a pair of horizontal necklaces.
    for i in range(11):
        a=math.tau*i/11+.16;r=7.65+.35*math.sin(i*1.6)
        plans.append({'layer':'fork_cover','source_index':i,'angle':a,'scale':.88,
                      'tilt':(-.065,.085,-.045,.045,-.075,.055,.035,-.055,.025,.065,-.04)[i],
                      'centre':Vector((r*math.cos(a),r*math.sin(a),17.75+1.05*math.sin(i*1.4)+.40*math.cos(i*.81)))})
    # A connected lower collar extends beneath the large fork into trunk space.
    # Unequal heights and radii follow the spaces between actual upper houses;
    # measured whole-leaf/shoot exclusions still reserve their built surfaces.
    collar_heights=(12.25,13.05,11.70,12.70,11.95,13.10,11.295081,12.30)
    collar_radii=(4.50,4.15,4.40,4.25,4.35,4.30,4.35,4.20)
    collar_scales=(.68,.62,.70,.65,.70,.62,.70,.67)
    for i in range(8):
        a=math.tau*i/8+.12;r=collar_radii[i]
        plans.append({'layer':'trunk_collar','source_index':(i*3+1)%11,'angle':a,'scale':collar_scales[i],
                      'tilt':(-.045,.08,-.06,.035,-.07,.045,0.,.055)[i],
                      'centre':Vector((r*math.cos(a),r*math.sin(a),collar_heights[i]))})
    # Fill the actual inner-fork slots seen between the original V5 upper
    # canopy and the new lower cover. These smaller complete V5 branches sit
    # INSIDE the original outline. Their targets are deliberately unequal in
    # angle/radius/height; no new large spheres, enlarged leaves or twig web.
    inner_bridges=(
        # angle, radius, height, uniform branch scale, prototype, whole pitch
        (.22,5.65,22.20,.62,0,-.12),
        (.93,5.25,23.00,.60,3,.09),
        (1.61,5.90,21.55,.64,6,-.07),
        (2.34,5.35,22.65,.59,8,.13),
        (3.04,5.95,21.85,.63,2,-.09),
        (3.77,5.45,23.10,.60,0,.08),
        (4.43,5.80,22.80,.64,6,-.11),
        (5.16,5.30,21.65,.62,8,.10),
        (5.86,6.05,22.55,.60,3,-.065),
    )
    for a,r,z,scale,source,tilt in inner_bridges:
        plans.append({'layer':'inner_fork_bridge','source_index':source,'angle':a,'scale':scale,'tilt':tilt,
                      'centre':Vector((r*math.cos(a),r*math.sin(a),z))})
    # The lower trunk cover is joined diagonally into the fork layer rather
    # than left as an isolated fringe above the houses. Smaller V5 branches
    # bridge the intervening heights from all sides, with architecture-aware
    # removal of whole leaves/stems instead of cutting the preserved leaf form.
    lower_bridges=(
        (.44,4.65,15.20,.59,6,-.10),
        (1.30,3.95,16.15,.56,0,.075),
        (2.23,4.75,14.75,.61,8,-.08),
        (3.10,4.10,15.80,.56,3,.10),
        (3.99,4.65,14.90,.60,6,-.065),
        (4.91,4.30,15.85,.61,0,.085),
        (5.78,4.90,14.65,.58,8,-.08),
    )
    for a,r,z,scale,source,tilt in lower_bridges:
        plans.append({'layer':'trunk_fork_transition','source_index':source,'angle':a,'scale':scale,'tilt':tilt,
                      'centre':Vector((r*math.cos(a),r*math.sin(a),z))})
    return plans


def _primary_curve_points(index):
    """Original primary centreline from scripts/build_scene.py, before remesh."""
    a=math.tau*index/11+.16;z=10.5+(index%3)*1.3;reach=12.8+(index%4)*1.2
    return [Vector((.7*math.cos(a),.7*math.sin(a),z)),
        Vector((4*math.cos(a-.1),4*math.sin(a-.1),z+3.0)),
        Vector((8.4*math.cos(a-.05),8.4*math.sin(a-.05),z+6.8)),
        Vector((reach*math.cos(a),reach*math.sin(a),23+(index%3)*1.2))]


def _primary_curve_sample(points,t):
    scaled=max(0,min(.999999,t))*3;i=int(scaled);u=scaled-i
    p0=points[max(0,i-1)];p1=points[i];p2=points[i+1];p3=points[min(3,i+2)]
    return .5*((2*p1)+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u*u*u)


def _surface_shoot_plans(wood_bvh,prototypes):
    """Place complete V5 shoots on actual outward/underside wood surfaces.

    The visible slots in the actual first and connected ground-view images
    are front faces of primary branches. More leaves behind those faces do
    not cover them. Original primary axes locate the limbs; ray casts onto
    the CURRENT evaluated wood find their physical outer surfaces. This is
    done around every primary, not just toward the production camera.
    """
    plans=[]
    for index in range(11):
        a=math.tau*index/11+.16;points=_primary_curve_points(index)
        radial=Vector((math.cos(a),math.sin(a),0));side=Vector((-radial.y,radial.x,0))
        prototype=prototypes[index]
        for station,base_t in enumerate((.425,.565,.710,.815)):
            t=base_t+.009*math.sin(index*1.7+station*.8)
            axis_point=_primary_curve_sample(points,t)
            axis=(_primary_curve_sample(points,min(.999,t+.008))-_primary_curve_sample(points,max(0,t-.008))).normalized()
            outward=radial-axis*radial.dot(axis);outward.normalize()
            lateral=side-axis*side.dot(axis);lateral.normalize()
            for face_side,side_weight in enumerate((-.70,0.,.70)):
                direction=(outward+lateral*side_weight).normalized()
                hit,normal,face,distance=wood_bvh.ray_cast(axis_point+direction*3.2,-direction,6.4)
                if hit is None or (hit-axis_point).length>2.7:
                    hit,normal,face,distance=wood_bvh.find_nearest(axis_point+direction*1.2)
                if hit is None:continue
                if normal.dot(direction)<0:normal=-normal
                centre=hit+direction*(.66+.07*math.sin(index+station+face_side))
                arm=(station+face_side+index%2)%prototype['branch_count']
                shoot=(2+station*2+face_side*3+index)%10
                group=prototype['group_start']+arm*10+shoot
                plans.append({'layer':'primary_surface_lower' if station<2 else 'primary_surface_upper',
                    'source_index':index,'source_shoot_group':group,'angle':a+.055*math.sin(station+face_side),
                    'scale':(.78,.75,.78,.73)[station],
                    'tilt':(-.14,.10,.065)[face_side]+.025*math.sin(index),
                    'centre':centre,
                    'placement_basis':{'source_primary':'Branch_Primary_%02d'%index,
                        'current_wood_owner':'SkyTree_MainTrunk_Hollow','source_curve_parameter':round(t,6),
                        'source_axis_point_m':_round(axis_point),'actual_surface_point_m':_round(hit),
                        'actual_surface_normal':_round(normal),'outward_surface_offset_m':round((centre-hit).length,6),
                        'method':'Original Catmull centreline locates the limb; current evaluated merged-wood BVH determines the actual attachment face.'}})
    return plans


def _make_patch(bpy,prototype,plan,index,assembly,foliage,structure,wood_bvh,blocked,env,leaf_id,group_id):
    source_angle=math.tau*plan['source_index']/11+.16;angle=plan['angle']-source_angle
    tangent=Vector((-math.sin(plan['angle']),math.cos(plan['angle']),0))
    rotation=Matrix.Rotation(plan.get('tilt',0.),4,tangent)@Matrix.Rotation(angle,4,'Z')
    scale=Matrix.Diagonal((plan['scale'],plan['scale'],plan['scale'],1))
    centre=plan['centre'].copy();matrix=None;selection=None
    # Raise only a branch whose measured house clearance would otherwise leave
    # almost no usable shoot. Never lower a branch into the entrance or roof.
    for lift in (0,.65,1.30):
        candidate=centre+Vector((0,0,lift));position=candidate-(rotation@scale@prototype['local_centre'].to_4d()).to_3d()
        matrix=Matrix.Translation(position)@rotation@scale
        selection=_select(prototype,matrix,blocked)
        # Keep the connector to actual trunk wood out of measured architecture.
        hit,normal,_,distance=wood_bvh.find_nearest(position)
        if hit is not None and any(blocked([hit.lerp(position,t)],.08) for t in (.15,.35,.55,.75,.95)):
            selection=([],{}, {'blocked_shoot_groups':len(prototype['groups']),'blocked_individual_leaves':0,'support_blocked_by_architecture':True})
        if len(selection[0])>=len(prototype['leaves'])*.35:break
    lids,gids,excluded=selection
    if not lids:return leaf_id,group_id,{'index':index,'layer':plan['layer'],'status':'omitted_for_architecture_clearance','leaf_count':0,**excluded}
    guide=bpy.data.objects.new('V7_LowerWind_%02d'%index,None);foliage.objects.link(guide);guide.parent=assembly
    guide.location=matrix.translation;guide.rotation_euler=rotation.to_euler();guide.scale=(plan['scale'],)*3;guide.empty_display_size=.18
    guide['v7_generated']=True
    base_rotation=guide.rotation_euler.copy()
    _driver(guide,'rotation_euler','%.9f+min(2,max(0,w))*.004*sin(frame*.014+%.5f)*sin(d*.01745329252)'%(base_rotation.x,index*.63),env,{'w':'wind_strength','d':'wind_direction'},0)
    _driver(guide,'rotation_euler','%.9f+min(2,max(0,w))*.004*sin(frame*.014+%.5f)*cos(d*.01745329252)'%(base_rotation.y,index*.63),env,{'w':'wind_strength','d':'wind_direction'},1)
    leaf,leaf_id,group_id=_copy_leaf_mesh(bpy,prototype,lids,'V7_LowerLeaves_%02d'%index,foliage,guide,100+index,3,leaf_id,group_id)
    branch=_copy_branch_subset(bpy,prototype,gids,'V7_LowerBranches_%02d'%index,foliage,guide,100+index)
    # Real wood carries every copied branch root to the actual main tree.
    target=matrix.translation;hit,normal,_,distance=wood_bvh.find_nearest(target)
    support=None
    if hit is not None:
        start=hit-normal*.16;mid=start.lerp(target,.5)+Vector((0,0,.12));vs=[];fs=[]
        if prototype.get('shoot_only',False):
            radius=min(.065,max(.022,distance*.018));tip_radius=.026*plan['scale']
        else:
            radius=min(.23,max(.075,distance*.05));tip_radius=.12*plan['scale']
        _tube(vs,fs,[start,mid,target],[radius,max(tip_radius,radius*.72),tip_radius],8)
        support=_mesh(bpy,'V7_LowerSupport_%02d'%index,vs,fs,structure,list(prototype['branches'].data.materials),parent=assembly)
    world=[matrix@v.co for v in leaf.data.vertices]
    return leaf_id,group_id,{'index':index,'layer':plan['layer'],'status':'created','source_leaf_object':prototype['object'].name,
        'source_branch_object':prototype['branches'].name,'leaf_count':len(lids),'retained_shoot_groups':len(gids),
        'uniform_prototype_scale':plan['scale'],'rotation_about_z_radians':angle,'whole_branch_pitch_radians':plan.get('tilt',0.),
        'whole_branch_rest_rotation_euler_radians':_round(base_rotation),'placement_lift_m':lift,
        'target_patch_centre_m':_round(centre+Vector((0,0,lift))),
        'actual_leaf_bounds_world_m':[_round([min(p[i] for p in world) for i in range(3)]),_round([max(p[i] for p in world) for i in range(3)])],
        'original_leaf_shape_and_smoothing_copied':True,'leaf_bases_kept_on_copied_stems':True,
        'exact_single_short_shoot_subset':prototype.get('shoot_only',False),'source_shoot_group':plan.get('source_shoot_group'),
        'placement_basis':plan.get('placement_basis'),
        'physical_support':support.name if support else None,'objects':[guide.name,leaf.name,branch.name],**excluded}


def _install_gold(bpy,env,leaf_objects,special_collection):
    mapping={};material_rows=[]
    golden={'Leaf_Main':((.68,.31,.025),(1.0,.46,.035)),
            'Leaf_Light':((.83,.46,.065),(1.0,.58,.070)),
            'Leaf_Shade':((.49,.19,.012),(.86,.32,.022))}
    for original in ('Leaf_Main','Leaf_Light','Leaf_Shade'):
        source=bpy.data.materials[original];mat=source.copy();mat.name='V7_Golden_'+original;mapping[source]=mat
        mat['v7_main_tree_leaf']=True;mat['v7_normal_state']='Actual V5 complete material copied; mix0 passes its original shader output unchanged.'
        nt=mat.node_tree;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        normal_link=out.inputs['Surface'].links[0];normal_socket=normal_link.from_socket;nt.links.remove(normal_link)
        base,emission=golden[original]
        gold=nt.nodes.new('ShaderNodeBsdfPrincipled');gold.name='V7_All_Leaves_Golden_Surface';gold.label='V7 authorised golden canopy, not verified film material';gold.location=(out.location.x-250,out.location.y-280)
        gold.inputs['Base Color'].default_value=(*base,1);gold.inputs['Roughness'].default_value=.80
        gold.inputs['Specular IOR Level'].default_value=.22;gold.inputs['Emission Color'].default_value=(*emission,1)
        _driver(gold.inputs['Emission Strength'],'default_value','.75*max(0,min(5,s))',env,{'s':'special_light_strength'})
        original_bsdf=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED' and n!=gold and 'frost' not in (n.name+n.label).lower()),None)
        if original_bsdf and original_bsdf.inputs['Normal'].is_linked:nt.links.new(original_bsdf.inputs['Normal'].links[0].from_socket,gold.inputs['Normal'])
        mix=nt.nodes.new('ShaderNodeMixShader');mix.name='V7_Full_Canopy_Gold_Mix';mix.location=(out.location.x-25,out.location.y)
        _driver(mix.inputs[0],'default_value','max(0,min(1,m))',env,{'m':'special_light_mix'})
        nt.links.new(normal_socket,mix.inputs[1]);nt.links.new(gold.outputs['BSDF'],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
        material_rows.append({'source':original,'material':mat.name,'baseline_diffuse_rgba':list(mat.diffuse_color),
                              'base_state_original_output_preserved':True,'gold_base_linear_rgb':list(base),'gold_emission_linear_rgb':list(emission),
                              'emission_strength_at_special_strength1':.75,'controls':['special_light_mix','special_light_strength']})
    for ob in leaf_objects:
        for i,mat in enumerate(ob.data.materials):
            if mat in mapping:ob.data.materials[i]=mapping[mat]
        ob['v7_main_tree_leaf']=True
    # Existing tiny lamp highlights are subordinate to the all-leaf effect.
    attenuated=[]
    for ob in special_collection.all_objects:
        if ob.type=='LIGHT' and ob.name.startswith(('SPECIAL_Crown_Light_','SPECIAL_Ground_Response_')):
            if ob.data.animation_data:
                for fc in ob.data.animation_data.drivers:
                    if fc.data_path=='energy':fc.driver.expression='.12*('+fc.driver.expression+')'
            ob.data.color=(1.0,.50,.13);attenuated.append(ob.name)
    for mat in bpy.data.materials:
        if mat.name.startswith('SPECIAL_Lamp_Emission_') and mat.use_nodes and mat.node_tree.animation_data:
            emission_paths={n.inputs['Emission Strength'].path_from_id('default_value') for n in mat.node_tree.nodes
                            if n.type=='BSDF_PRINCIPLED' and 'Emission Strength' in n.inputs}
            for fc in mat.node_tree.animation_data.drivers:
                if fc.data_path in emission_paths:
                    fc.driver.expression='.12*('+fc.driver.expression+')'
    # Area emitters are placed below the leaf cover and aim at the tree and
    # nearby ground, giving Eevee an explicit dynamic illumination response.
    lights=[]
    for i in range(11):
        a=math.tau*i/11+.16;r=7.4
        position=Vector((r*math.cos(a),r*math.sin(a),13.6+.4*math.sin(i*1.2)))
        target=Vector((2.4*math.cos(a),2.4*math.sin(a),7.4))
        lights.append(('Branch_%02d'%i,position,target,125.,3.6))
    for i,a in enumerate((-.95,-1.57,-2.25,.55,2.3)):
        position=Vector((8.1*math.cos(a),8.1*math.sin(a),6.5))
        target=Vector((10.0*math.cos(a),10.0*math.sin(a),.4))
        lights.append(('Ground_%02d'%i,position,target,95.,3.8))
    light_rows=[]
    for label,pos,target,power,size in lights:
        data=bpy.data.lights.new('V7_Golden_Response_'+label,'AREA');data.energy=0;data.color=(1.0,.53,.14);data.shape='DISK';data.size=size
        ob=bpy.data.objects.new(data.name,data);special_collection.objects.link(ob);ob.location=pos
        ob.rotation_euler=(target-pos).to_track_quat('-Z','Y').to_euler()
        _driver(data,'energy','%.4f*max(0,min(1,m))*max(0,min(5,s))'%power,env,{'m':'special_light_mix','s':'special_light_strength'})
        ob['v7_semantics']='Synchronized direct golden-crown illumination for trunk/ground; not static baked GI or a claim that emission alone lights Eevee.'
        light_rows.append({'object':ob.name,'location_m':_round(pos),'target_m':_round(target),'watts_at_mix1_strength1':power,'size_m':size})
    env.id_properties_ui('special_light_mix').update(min=0,max=1,description='V7: all main-tree leaves transition continuously from original V5 to golden/yellow; original small fixtures are secondary.')
    env.id_properties_ui('special_light_strength').update(min=0,max=5,description='V7: controls golden leaf emission and synchronized physical lights; at0 leaves can stay gold without glow.')
    glare_record=None
    compositor=bpy.context.scene.node_tree
    if compositor:
        glare=compositor.nodes.get('SPECIAL_Optical_Glow')
        if glare and glare.type=='GLARE':
            _driver(glare,'threshold','1.4-.70*max(0,min(1,m))',env,{'m':'special_light_mix'})
            glare_record={'node':glare.name,'type':glare.glare_type,'quality':glare.quality,
                          'mix_unchanged':float(glare.mix),'size_unchanged':int(glare.size),
                          'threshold_at_mix0':1.4,'threshold_at_mix1':.70,
                          'expression':'1.4-.70*max(0,min(1,m))',
                          'purpose':'Allow the whole golden leaf surface a restrained optical halo without raising emission until leaf contours disappear; normal V5 threshold unchanged at mix0.'}
    return {'materials':material_rows,'main_tree_leaf_objects':len(leaf_objects),
            'all_main_tree_leaves_included':sum(int(o.get('v5_leaf_count',0)) for o in leaf_objects),
            'new_synchronized_area_lights':light_rows,'old_fixture_light_multiplier':.12,'old_light_objects':attenuated,
            'normal_state_geometry_or_color_shift':False,'native_glare':glare_record,
            'film_evidence':SPECIAL_NOTICE,'authorisation':'V7 user explicitly requests all-leaf golden state; appearance is an original extension, not a verified film-frame claim.'}


def apply(bpy,root=None):
    scene=bpy.context.scene
    if scene.get('V7_Canopy_Version')==VERSION:return {'version':'V7','status':'already_applied','master_saved_by_module':False}
    if scene.get('V6_Foliage_Version'):raise RuntimeError('V7 must start from actual V5 Master, not V6 leaf geometry.')
    scene.frame_set(1);bpy.context.view_layer.update();env=bpy.data.objects['ENV_Control']
    foliage=bpy.data.collections['TREE_FOLIAGE'];structure=bpy.data.collections['TREE_STRUCTURE'];special=bpy.data.collections['SPECIAL_LIGHTS']
    originals=[ob for ob in foliage.all_objects if ob.type=='MESH' and int(ob.get('v5_leaf_count',0))>0]
    old_count=sum(int(ob['v5_leaf_count']) for ob in originals)
    if old_count!=10528:raise RuntimeError('Expected the actual saved V5 10,528-leaf source; got %d'%old_count)
    prototypes={i:_prototype(bpy.data.objects['V5_CrownLeaves_%02d'%i],bpy.data.objects['V5_CrownBranches_%02d'%i]) for i in range(11)}
    blocked,architecture_records=_architecture_clearance(bpy)
    verts,faces,_=_evaluated_geometry(bpy,[bpy.data.objects['SkyTree_MainTrunk_Hollow']]);wood_bvh=BVHTree.FromPolygons(verts,faces)
    assembly=bpy.data.objects.new('V7_Lower_Canopy_Assembly',None);foliage.objects.link(assembly);assembly.empty_display_size=.30
    assembly['v7_generated']=True;rows=[];leaf_id=700000;group_id=70000
    plans=_patch_plans()+_surface_shoot_plans(wood_bvh,prototypes)
    for index,plan in enumerate(plans):
        prototype=prototypes[plan['source_index']]
        if 'source_shoot_group' in plan:prototype=_shoot_prototype(prototype,plan['source_shoot_group'])
        leaf_id,group_id,row=_make_patch(bpy,prototype,plan,index,assembly,foliage,structure,wood_bvh,blocked,env,leaf_id,group_id)
        rows.append(row)
    leaf_objects=[ob for ob in foliage.all_objects if ob.type=='MESH' and int(ob.get('v5_leaf_count',0))>0]
    # Stable ranks can be added to original V5 geometry without moving a vertex
    # or changing a material, smooth flag, shape key or its leaf ID.
    for ob in originals:
        me=ob.data
        if 'v7_leaf_rank' in me.attributes:continue
        gids=me.attributes['v5_leaf_group'];ids=me.attributes['v5_leaf_id'];groups={}
        for face in me.polygons:groups.setdefault(gids.data[face.index].value,set()).add(ids.data[face.index].value)
        rank_map={}
        ranks={ordinal:rank for rank,ordinal in enumerate(RANK_ORDER)}
        for group in groups.values():
            for ordinal,lid in enumerate(sorted(group)):rank_map[lid]=ranks.get(ordinal,ordinal)
        # Adding a CustomData layer can invalidate existing RNA attribute/data
        # references. Resolve all source IDs before creating the new layer.
        rank_values=[rank_map[ids.data[p.index].value] for p in me.polygons]
        attr=me.attributes.new('v7_leaf_rank','INT','FACE');attr.data.foreach_set('value',rank_values)
    gold=_install_gold(bpy,env,leaf_objects,special)
    scene['V7_Canopy_Version']=VERSION;scene['V7_Leaf_Count']=sum(int(ob['v5_leaf_count']) for ob in leaf_objects)
    scene['V7_Canopy_Design']='Actual V5 leaf style restored; same original upper crown plus overlapping lower branch/trunk cover; whole-tree golden state is an authorised extension.'
    bpy.context.view_layer.update()
    report={'version':'V7','build_version':VERSION,'status':'applied','source_version':'Actual saved V5 Master',
            'preserved_original_leaf_count':old_count,'added_leaf_count':sum(r['leaf_count'] for r in rows),
            'total_main_tree_leaf_count':scene['V7_Leaf_Count'],'original_leaf_geometry_changed':False,
            'original_leaf_normal_style_changed':False,'original_normal_state_material_output_changed':False,
            'added_patch_count':sum(r['status']=='created' for r in rows),'patches':rows,
            'added_full_branch_patch_count':sum(r['status']=='created' and not r.get('exact_single_short_shoot_subset',False) for r in rows),
            'added_single_shoot_patch_count':sum(r['status']=='created' and r.get('exact_single_short_shoot_subset',False) for r in rows),
            'coverage_revision':{'basis':'Targeted correction from the actual first and connected V7 base/golden production-study images.',
                'observed_issue':'Brown inner-fork slots remained prominent; two nearly horizontal added foliage bands appeared disconnected.',
                'changes':['Staggered complete V5 copied branch heights and gentle whole-branch pitch.',
                    'Smaller overlapping V5 branches bridge inner forks inside the existing upper outline.',
                    'Additional smaller branches connect the lower trunk cover diagonally into the fork cover from all sides.',
                    'Exact V5 individual short-shoot subsets overlap actual outward/underside primary-wood faces; original axis stations are resolved onto current geometry by BVH ray casting.'],
                'unchanged':['All original 10528 V5 leaf coordinates and their shape style','V5 original complete baseline leaf shaders',
                    'Whole-gold material values, physical light powers and Glare threshold transition'],
                'geometry_claim':'Actual retained geometry/counts/bounds are listed per patch after architecture exclusions; proposed centres alone are not claimed as finished coverage.'},
            'architecture_exclusions':architecture_records,'golden_state':gold,
            'lod_contract':{'face_int':['v5_leaf_id','v5_leaf_group','v5_leaf_role','v7_leaf_rank'],
                'point_float_vector':['v5_leaf_center','v5_leaf_base'],'leaf_topology':'Exact V5 closed8vertex12triangle shapes with original smoothing; never V6 thin-leaf custom normals.',
                'new_leaf_ids_start':700000,'new_group_ids_start':70000,'original_ids_unchanged':True,
                'role3':'New continuous lower fork/trunk coverage; preserve minimum leaves in every short-shoot group.',
                'rank_order_for_14_leaves':list(RANK_ORDER),'main_tree_marker':'object v7_main_tree_leaf and material v7_main_tree_leaf; courtyard shrubs remain normal.'},
            'preserved':['V5 main trunk, primary branches, roots, upper leaf canopy and its shape','V5 leaf coordinates and native seasonal/wind shape keys','Door, windows, interior, houses, terrain, route and cameras','All native environment controls, preset actions and timeline ranges'],
            'evidence_level':'User-authorised original extension based on actual V5 project; not official botanical dimensions or film-certified whole-gold design.',
            'limits':['Architecture exclusion is applied to newly placed foliage using measured evaluated geometry; it is not a global zero-intersection claim.',
                      'Uniform branch scaling changes leaf absolute size while preserving V5 shape proportions and fold curvature.',
                      'Separate real area lights provide dynamic native response; no claim of automatic Eevee indirect illumination from emission alone.'],
            'master_saved_by_module':False,'rendered_by_module':False}
    return report


build=apply
