"""Continue the eleven old capped primary branches into the existing crown.

The old primary tubes were capped at radius .26 m, merged into the V3 trunk,
and left exposed when their former secondary/twig objects were replaced.
This focused pass adds tapered wooden continuations at those actual ends,
paired where the existing leaf layout supports a split and single otherwise.
No existing wood, leaf mesh, leaf object, wind parent, material, cavity,
or crown guide is moved or remeshed.  There are no Boolean operations.

Call apply(bpy) on the V4 scene after refine_canopy.apply().  Saving and
rendering remain the caller's responsibility.
"""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geometry_utils import mesh, add_tube


VERSION='V4_Primary_Terminal_Forks_2026-12-01'
STEM_TIPS=((1.42,.03,.18),(1.12,.73,.69),(.95,-.65,-.45))


def _source_endpoints():
    result=[]
    for i in range(11):
        a=math.tau*i/11+.16
        z=10.5+(i%3)*1.3
        reach=12.8+(i%4)*1.2
        p2=Vector((8.4*math.cos(a-.05),8.4*math.sin(a-.05),z+6.8))
        end=Vector((reach*math.cos(a),reach*math.sin(a),23+(i%3)*1.2))
        result.append((i,end,(end-p2).normalized()))
    return result


def _bezier(p0,p1,p2,p3,steps=12):
    result=[]
    for i in range(steps+1):
        t=i/steps;u=1-t
        result.append(p0*u**3+p1*(3*u*u*t)+p2*(3*u*t*t)+p3*t**3)
    return result


def _candidate_targets(cap,axis,cloud):
    candidates=[];upward_candidates=[]
    for shoot,kind,point in cloud:
        delta=point-cap;dist=delta.length
        if not .55<dist<6.0:continue
        advance=delta.dot(axis)
        direction=delta/dist
        # Favor nearby true stem tips in the existing canopy and a forward
        # tangent. A slight lateral tendency makes a split, not a longer log.
        score=dist+.55*(1-direction.dot(axis))+(0.16 if kind=='shoot_center' else 0)
        row=(score,shoot,kind,point,advance,direction)
        if advance>=.035:candidates.append(row)
        elif delta.z>.10 and direction.dot(axis)>-.35:upward_candidates.append(row)
    if not candidates:
        # A source limb can already overshoot the forward edge of its leaf
        # volume. Its child growth may then turn upward into existing leaves,
        # with one gentle bend (at most about110 degrees), never a return loop.
        candidates=upward_candidates
    if not candidates:
        raise RuntimeError('No forward or gently upward leaf-volume target within6m for a source primary tip.')
    candidates.sort(key=lambda row:(row[0],row[1],row[2]))
    first=candidates[0]
    second=None
    for row in candidates[1:]:
        if row[1]!=first[1] and row[5].dot(first[5])<.94:
            second=row;break
    if second is None:
        for row in candidates[1:]:
            if row[1]!=first[1] and row[5].dot(first[5])<.985:
                second=row;break
    if second is None:
        # Prefer distinct shoots; the recorded angle shows the
        # narrow split in this locally constrained existing leaf volume.
        second=next((row for row in candidates[1:] if row[1]!=first[1]),None)
    if second is None:
        # At the crown edge both continuations can naturally enter separate
        # stems of one existing leaf spray. They still require distinct actual
        # target points and the same forward-projection constraint above.
        second=next((row for row in candidates[1:]
                     if row[2].startswith('existing_stem_tip_')
                     and (row[3]-first[3]).length>.18),None)
    # A boundary leader may have just one legitimate leaf-bearing endpoint.
    # Finish it as a single finely tapered terminal instead of fabricating a
    # second branch, moving foliage, or returning backwards into the trunk.
    return first,second


def apply(bpy):
    scene=bpy.context.scene
    if scene.get('V4_Primary_Terminal_Forks')==VERSION:
        return {'version':VERSION,'status':'already_applied','source_primary_tip_count':11,'existing_leaf_objects_changed':0}
    saved_frame,saved_subframe=scene.frame_current,scene.frame_subframe
    scene.frame_set(1);bpy.context.view_layer.update()
    collection=bpy.data.collections['TREE_STRUCTURE']
    wood=bpy.data.objects['SkyTree_MainTrunk_Hollow']
    leaf_objects=sorted([o for o in bpy.data.collections['TREE_FOLIAGE'].objects if o.name.startswith('V4_LeafShoot_')],key=lambda ob:ob.name)
    if not leaf_objects:raise RuntimeError('Run refine_canopy.apply() before the focused primary-tip pass.')
    leaf_count=sum(int(ob.get('solid_leaves',18)) for ob in leaf_objects)
    cloud=[]
    for ob in leaf_objects:
        transform=ob.matrix_world
        for index,p in enumerate(STEM_TIPS):cloud.append((ob.name,'existing_stem_tip_%d'%index,transform@Vector(p)))
        center=sum((Vector(p) for p in ob.bound_box),Vector())/8
        cloud.append((ob.name,'shoot_center',transform@center))
    dg=bpy.context.evaluated_depsgraph_get();ev=wood.evaluated_get(dg);data=ev.to_mesh()
    vertices=[ev.matrix_world@v.co for v in data.vertices]
    bvh=BVHTree.FromPolygons(vertices,[tuple(p.vertices) for p in data.polygons],epsilon=.0001)
    ev.to_mesh_clear()
    plans=[]
    # Plan every end before adding objects, so an absent source/target cannot
    # leave a partly applied set of extensions.
    for index,source_end,axis in _source_endpoints():
        hit,normal,face,distance=bvh.ray_cast(source_end+axis*1.10,-axis,3.0)
        if hit is None:raise RuntimeError('Source Branch_Primary_%02d end was not found on the actual merged wood.'%index)
        cap=hit.copy();near=[]
        for v in vertices:
            delta=v-cap
            if delta.length_squared>1.8**2:continue
            advance=delta.dot(axis);radial=(delta-axis*advance).length
            if radial<.68 and -.85<advance<.20:near.append((advance,radial))
        if not near:raise RuntimeError('No bounded terminal surface for Branch_Primary_%02d.'%index)
        leading=max(a for a,r in near if a>-.20)
        cap+=axis*max(0,leading)
        cap_radii=[r for a,r in near if -.28<a<.12]
        base_radii=[r for a,r in near if -.82<a<-.40]
        # At the old cap plane the continuation is never narrower than the
        # original .26m cap. Its first ring, by contrast, must be hidden inside
        # the actual earlier wood cross-section rather than making a collar.
        cap_radius=max(.285,min(.43,max(cap_radii,default=.26)+.026))
        anchor=cap-axis*.62
        u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.94 else Vector((1,0,0))).normalized()
        v=axis.cross(u).normalized();anchor_surface_radii=[]
        for j in range(12):
            side=u*math.cos(j*math.tau/12)+v*math.sin(j*math.tau/12)
            surface=bvh.ray_cast(anchor+side*1.0,-side,2.0)[0]
            if surface is not None:
                radius=(surface-anchor).dot(side)
                if .06<radius<.72:anchor_surface_radii.append(radius)
        base_radius=max(.075,min(anchor_surface_radii,default=min(base_radii,default=.25))*.80)
        try:first,second=_candidate_targets(cap,axis,cloud)
        except RuntimeError as error:
            raise RuntimeError('Branch_Primary_%02d: %s'%(index,error)) from error
        targets=(first,second) if second is not None else (first,)
        minimum_advance=min(target[4] for target in targets)
        fork_advance=min(.16,.30*minimum_advance) if minimum_advance>=.035 else .08
        fork=cap+axis*fork_advance
        plans.append({'index':index,'source_end':source_end,'axis':axis,'cap':cap,'anchor':anchor,
                      'cap_radius':cap_radius,'base_radius':base_radius,'fork':fork,'targets':targets})
    records=[]
    for plan in plans:
        index=plan['index'];cap=plan['cap'];axis=plan['axis'];fork=plan['fork'];r=plan['cap_radius']
        vs=[];fs=[];mi=[]
        # The root cap is fully inside the old wood. Around the old exposed
        # cap, the new cross-section surrounds that cap before tapering away.
        add_tube(vs,fs,mi,[plan['anchor'],cap-axis*.25,cap,fork],
                 [plan['base_radius'],max(r,plan['base_radius']*.97),r,r*.82],0,20)
        target_records=[]
        for side,target in enumerate(plan['targets']):
            _,shoot,kind,endpoint,advance,_=target
            start=fork-axis*(.035 if side else 0)
            delta=endpoint-start;length=delta.length;direction=delta/length
            actual_advance=delta.dot(axis)
            # Forward targets keep monotone tangent projection. At a crown
            # edge, an upward target uses a short initial tangent and one
            # broad bend through the existing leaf volume.
            handle=min(.43,length*.25,max(.005,actual_advance*.33)) if actual_advance>=.035 else min(.16,length*.15)
            p1=start+axis*handle
            p2=endpoint-direction*min(.48,length*.25)
            points=_bezier(start,p1,p2,endpoint,14 if side==0 else 12)
            radii=[]
            root_radius=r*(.82 if side==0 else .47)
            tip_radius=.006 if side==0 else .004
            for i in range(len(points)):
                t=i/(len(points)-1)
                radii.append(tip_radius+(root_radius-tip_radius)*(1-t)**1.55)
            add_tube(vs,fs,mi,points,radii,0,14 if side==0 else 12)
            target_records.append({'existing_leaf_shoot':shoot,'target_kind':kind,'world_endpoint_m':[round(v,5) for v in endpoint],
                                   'source_tangent_advance_m':round(advance,5),'new_branch_length_chord_m':round(length,5),
                                   'growth_direction_rule':'forward' if advance>=.035 else 'gentle_upward_crown_edge_bend',
                                   'terminal_radius_m':tip_radius,'new_leaf_objects':0})
        name='V4_Primary_Tip_Fork_%02d'%index
        ob=mesh(bpy,name,vs,fs,collection,['Bark_Main'],mi,smooth=True)
        ob['growth_level']='Existing primary cap -> continuous tapered leader -> fine terminal stems inside existing leaf volumes.'
        ob['source_primary_branch']='Branch_Primary_%02d'%index
        ob['root_contact']='First0.62m intentionally embeds in original living wood; old visible cap is enclosed by the growing continuation. No floating leaf cover.'
        ob['leaves_changed']=0
        a=plan['targets'][0][5];b=plan['targets'][-1][5]
        records.append({'source_primary_branch':'Branch_Primary_%02d'%index,'current_primary_owner':wood.name,'extension_object':name,
                        'source_endpoint_m':[round(v,5) for v in plan['source_end']],
                        'actual_terminal_surface_m':[round(v,5) for v in cap],
                        'embedded_start_m':[round(v,5) for v in plan['anchor']],
                        'original_source_cap_radius_m':.26,'continuation_cap_radius_m':round(r,5),
                        'embedded_first_ring_radius_m':round(plan['base_radius'],5),
                        'embedded_length_m':.62,'paired_direction_angle_degrees':round(math.degrees(math.acos(max(-1,min(1,a.dot(b))))),3),
                        'terminal_profile':'paired_fork' if len(plan['targets'])==2 else 'single_tapered_leader',
                        'fork_targets':target_records,'target_shoot_shared':len(plan['targets'])==2 and plan['targets'][0][1]==plan['targets'][1][1],
                        'polygons':len(ob.data.polygons)})
    scene['V4_Primary_Terminal_Forks']=VERSION
    scene.frame_set(saved_frame,subframe=saved_subframe)
    return {'version':VERSION,'status':'applied','issue_id':'CROWN-04','source_primary_tip_count':11,
            'original_problem':'Original primary tube radius ended at0.26m and its closed cap remained after V3 removed the secondary/twig objects; V4 crown supports did not continue those old ends.',
            'method':'Source-derived endpoint positions, actual merged-wood surface anchoring, cap-enclosing continuous leader and forward-preferred tapered terminals in existing leaf volumes; source limbs at the crown edge may turn gently upward into those same leaves.',
            'extensions':records,'new_objects':len(records),
            'primary_tips_processed':len(records),
            'fork_count':sum(len(plan['targets'])==2 for plan in plans),
            'terminal_stem_count':sum(len(plan['targets']) for plan in plans),
            'single_tapered_leaders':sum(len(plan['targets'])==1 for plan in plans),'leaf_count_unchanged':True,
            'existing_leaf_shoot_count':len(leaf_objects),'existing_solid_leaf_count':leaf_count,'new_leaf_objects':0,
            'solid_leaf_count_before':leaf_count,'solid_leaf_count_after':leaf_count,
            'existing_leaf_objects_changed':0,'existing_main_wood_vertices_changed':0,'global_remesh_or_boolean':False,
            'geometry_scope':'Only new terminal wooden continuations. Main trunk, original branch body, entire crown distribution, architecture, terrain and all original leaf transforms remain unchanged.',
            'intentional_contact':'Embedded branch roots and overlapping fork bases are deliberate same-wood growth junctions; cap surfaces are inside the continuation, not exposed cut faces.',
            'wind_note':'Existing leaf shoots keep their original wind parents and supporting hierarchy. The new static thin terminal ends lie within those leaf volumes; no leaf is detached or reassigned.',
            'evidence_level':'本项目设计扩充：补足原工程粗枝末端的自然渐细和分叉，不宣称电影官方树木构造。',
            'module_source':'scripts/v4/refine_branch_tips.py',
            'source_provenance':{'primary_centerlines':'scripts/build_scene.py: 11 Branch_Primary tubes; angle=2*pi*i/11+.16, reach=12.8+(i%4)*1.2, endz=23+(i%3)*1.2, terminal radius=.26m.',
                                 'merged_current_owner':'scripts/v3/repair_structure.py: primary branches merged into SkyTree_MainTrunk_Hollow.',
                                 'removed_original_fine_tips':'scripts/v3/repair_foliage_layout.py removes Branch_Secondary_* and Twig_*.',
                                 'preserved_existing_leaf_growth':'scripts/v4/refine_canopy.py creates fixed-seed V4_LeafShoot_*; this pass reads target positions only.'},
            'master_saved_by_module':False}
