"""V3: connected wood, a real clear entrance, and supported treehouse bays.

Uses only existing scene materials. Called by the main integration script;
does not save a blend file. Original geometry is retained in checkpoint 05.
"""
import math, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def apply(bpy):
    report={'scope':'tree structure / entry / bay attachments', 'materials_changed':False,
            'issues_addressed':[], 'operations':[], 'bay_clearance':[]}
    col=bpy.data.collections['TREE_STRUCTURE'];house=bpy.data.collections['TREEHOUSE']
    interior=bpy.data.collections['INTERIOR']
    M=bpy.data.materials
    scene=bpy.context.scene;scene.frame_set(1)

    def objmesh(name,verts,faces,collection,mat,smooth=False):
        me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(verts,[],faces);me.update()
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
        ob=bpy.data.objects.new(name,me);collection.objects.link(ob)
        if mat:me.materials.append(M[mat])
        for p in me.polygons:p.use_smooth=smooth
        return ob
    def remove(ob):
        if ob:bpy.data.objects.remove(ob,do_unlink=True)
    def select(ob):
        bpy.ops.object.select_all(action='DESELECT');ob.hide_set(False);ob.select_set(True);bpy.context.view_layer.objects.active=ob
    def bevel(ob,width=.04):
        mod=ob.modifiers.new('V3 edge thickness','BEVEL');mod.width=width;mod.segments=3
    def box(name,loc,size,collection,mat,parent=None):
        x,y,z=[v/2 for v in size]
        verts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        ob=objmesh(name,verts,faces,collection,mat);ob.parent=parent;ob.location=loc;bevel(ob,min(.035,min(size)*.18));return ob
    def tube(name,points,radii,collection,mat,parent=None,sides=12):
        pts=[Vector(p) for p in points];vs=[];fs=[]
        for i,p in enumerate(pts):
            axis=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.94 else Vector((1,0,0))).normalized();v=axis.cross(u)
            for j in range(sides):vs.append(tuple(p+radii[i]*(u*math.cos(j*math.tau/sides)+v*math.sin(j*math.tau/sides))))
        for i in range(len(pts)-1):
            for j in range(sides):a=i*sides+j;b=i*sides+(j+1)%sides;fs.append((a,b,b+sides,a+sides))
        fs += [tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))]
        ob=objmesh(name,vs,fs,collection,mat,True);ob.parent=parent;return ob
    def curve(name,points,depth,collection,mat,radii=None):
        cu=bpy.data.curves.new(name+'_Curve','CURVE');cu.dimensions='3D';cu.bevel_depth=depth;cu.bevel_resolution=2;cu.use_fill_caps=True
        sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
        for i,(point,co) in enumerate(zip(sp.points,points)):
            point.co=(*co,1);point.radius=radii[i] if radii else 1
        ob=bpy.data.objects.new(name,cu);collection.objects.link(ob);cu.materials.append(M[mat]);return ob
    def outline(w,h,z0,n=32):
        r=w/2;spring=z0+h-r
        return [(-r,z0),(r,z0),(r,spring)]+[(r*math.cos(i*math.pi/n),spring+r*math.sin(i*math.pi/n)) for i in range(1,n+1)]
    def arch(name,w,h,z0,y0,y1):
        p=outline(w,h,z0);n=len(p);vs=[(x,y0,z) for x,z in p]+[(x,y1,z) for x,z in p]
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        return objmesh(name,vs,faces,col,None)
    def cylinder(name,r,depth,center,direction=None):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r,depth=depth,location=center)
        ob=bpy.context.object;ob.name=name
        if direction:ob.rotation_euler=Vector(direction).to_track_quat('Z','Y').to_euler()
        return ob
    def cut(ob,cutter):
        hidden=ob.hide_viewport;hidden_local=ob.hide_get()
        curves=[]
        if ob.animation_data:
            for f in ob.animation_data.drivers:
                if f.data_path in ('hide_viewport','hide_render'):
                    curves.append((f,f.mute));f.mute=True
        ob.hide_viewport=False;select(ob)
        mod=ob.modifiers.new('V3 real opening','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
        bpy.ops.object.modifier_apply(modifier=mod.name)
        ob.hide_viewport=hidden;ob.hide_set(hidden_local)
        for f,mute in curves:f.mute=mute
    def gh(x,y):return 1.55*math.exp(-((x*x+y*y)**.5/34)**2)-1.55
    def shorten_root(ob):
        coords=[ob.matrix_world@v.co for v in ob.data.vertices]
        maximum=max(math.hypot(p.x,p.y) for p in coords);changed=0
        if maximum<=9.15:return changed
        inv=ob.matrix_world.inverted()
        for v,p in zip(ob.data.vertices,coords):
            r=math.hypot(p.x,p.y)
            if r>7.8:
                t=min(1,max(0,(r-7.8)/(maximum-7.8)));e=t*t*(3-2*t)
                nr=7.8+(r-7.8)*(1.35/(maximum-7.8));p.x*=nr/r;p.y*=nr/r
                p.z=(1-e)*p.z+e*(gh(p.x,p.y)-.10)
                v.co=inv@p;changed+=1
        ob.data.update();return changed

    # Separate roots formerly remained inside the room because only the trunk
    # had a cavity. Merge the structural wood, then cut all room voids together.
    wood=[o for o in list(col.objects) if o.name.startswith(('SkyTree_MainTrunk_Hollow','Root_Buttress_','Branch_Primary_'))]
    root_changes={o.name:shorten_root(o) for o in wood if o.name.startswith('Root_')}
    for ob in list(col.objects):
        if ob.name.startswith('Root_Ridge_'):remove(ob)
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();vs=[];fs=[]
    for ob in wood:
        ev=ob.evaluated_get(dg);me=ev.to_mesh();offset=len(vs)
        vs.extend(tuple(ev.matrix_world@v.co) for v in me.vertices)
        fs.extend(tuple(offset+i for i in p.vertices) for p in me.polygons);ev.to_mesh_clear()
    joined=objmesh('V3_Joined_Structural_Wood',vs,fs,col,'Bark_Main',True)
    for ob in wood:remove(ob)
    joined.name='SkyTree_MainTrunk_Hollow';select(joined)
    rem=joined.modifiers.new('V3 continuous living wood','REMESH');rem.mode='VOXEL';rem.voxel_size=.12;rem.adaptivity=.025;rem.use_smooth_shade=True
    bpy.ops.object.modifier_apply(modifier=rem.name)
    sm=joined.modifiers.new('V3 rounded branch and root junctions','SMOOTH');sm.factor=.48;sm.iterations=4;bpy.ops.object.modifier_apply(modifier=sm.name)
    room=cylinder('V3_RoomVoid',3.62,5.70,(0,0,3.18));cut(joined,room)
    entry=arch('V3_EntryVoid',3.18,4.08,.58,-8.8,0);cut(joined,entry)
    for ob in [o for o in bpy.data.objects if o.name.startswith('Snow_Root_') and o.type=='MESH']:
        shorten_root(ob);cut(ob,room);cut(ob,entry)
    remove(room);remove(entry)
    window_angles=[-.30*math.pi,-.77*math.pi,.05*math.pi,.82*math.pi]
    for i,a in enumerate(window_angles):
        direction=Vector((math.cos(a),math.sin(a),0))
        cutter=cylinder('V3_WindowVoid',.65,5.2,direction*4.45+Vector((0,0,3.2)),direction);cut(joined,cutter);remove(cutter)
    for p in joined.data.polygons:p.use_smooth=True
    report['issues_addressed'] += ['Independent root bases intruded into the ground-floor room.',
        'Separate primary branch shells left sharp intersecting seams.',
        'Root tips rose up through the inner courtyard road.']
    report['operations'].append({'joined_structural_objects':len(wood),'wood_voxel_size_m':.12,'structural_polygons':len(joined.data.polygons),'root_vertices_reshaped':root_changes,'room_clear_radius_m':3.62})

    # The opening has a lined wall thickness and a clear, outward-swinging leaf.
    for ob in list(house.objects):
        if ob.name.startswith(('Entry_Step_','Entry_Outer_Timber_Frame','Entry_Inner_Gold_Frame')):remove(ob)
    for ob in list(interior.objects):
        if ob.name.startswith('Entry_Thickness_') or ob.name=='Entry_Threshold':remove(ob)
    bounds=[(-7.75,-7.22,.10,3.8),(-7.22,-6.78,.275,3.6),(-6.78,-6.34,.45,3.4),(-6.34,-6.05,.625,3.2)]
    for i,(front,back,top,width) in enumerate(bounds):
        bottom=min(gh(0,front)-.07,top-.18)
        box('V3_Entry_Step_%02d'%i,(0,(front+back)/2,(top+bottom)/2),(width,back-front+.018,top-bottom),house,'Stone_Warm')
    box('V3_Entry_Connected_Landing',(0,-4.575,.512),(2.76,2.95,.22),house,'Wood_Warm')
    inside=outline(2.82,3.82,.625);outside=outline(3.18,4.08,.58);n=len(inside)
    verts=[(x,y,z) for y in (-5.75,-3.15) for x,z in inside]+[(x,y,z) for y in (-5.75,-3.15) for x,z in outside]
    faces=[]
    for i in range(1,n):
        j=(i+1)%n
        faces.extend([(i,j,j+n,i+n),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
    faces.extend([(0,n,3*n,2*n),(1,2*n+1,3*n+1,n+1)])
    objmesh('V3_Entry_Solid_Arch_Reveal',verts,faces,house,'Wood_Warm')
    for name,w,h,z,y,depth,material in [
        ('V3_Entry_Outer_Frame',3.16,4.02,.60,-5.80,.12,'Wood_Edge'),
        ('V3_Entry_Inner_Frame',2.86,3.86,.625,-5.84,.055,'Wood_Light')]:
        p=outline(w,h,z);curve(name,[(x,y,zz) for x,zz in p[1:]+[p[0]]],depth,house,material)
    hinge=bpy.data.objects.get('Door_Hinge_Open')
    if hinge:
        hinge.location=(-1.27,-5.77,.66);hinge.rotation_euler.z=math.radians(-92);hinge.scale=(.97,1,.94)
        hinge['V3_reason']='Outward swing clears the thick arched reveal, roots and main walking lane.'
    knob=bpy.data.objects.get('Door_Brass_Handle')
    if knob:knob.location.z=1.06
    report['operations'].append({'entry':'four supported risers, connected landing and solid lined arch','door_swing_degrees':-92,'door_opens':'outward','inside_floor_z_m':.625,'entry_clear_width_m':2.82,'central_clear_lane_width_m':1.2})

    def bvh(ob):
        bpy.context.view_layer.update();d=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(d);me=ev.to_mesh()
        tree=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons],epsilon=.001)
        ev.to_mesh_clear();return tree
    wood_bvh=bvh(joined)
    # Round window frames follow the actual outside of the new joined wood.
    for i,a in enumerate(window_angles):
        radial=Vector((math.cos(a),math.sin(a),0));tangent=Vector((-radial.y,radial.x,0));radii=[]
        for side in (-1,1):
            hit=wood_bvh.ray_cast(radial*9+tangent*(.95*side)+Vector((0,0,3.2)),-radial,12)[0]
            if hit:radii.append(Vector((hit.x,hit.y,0)).dot(radial))
        surface=sum(radii)/len(radii) if radii else 4.55;target=surface+.055;delta=radial*(target-4.37)
        for ob in list(house.objects):
            if ob.name.startswith(('Window_Round_Frame_%d'%i,'Window_Glazing_%d'%i,'Window_Mullion_%d'%i)):
                ob.location+=delta
                if ob.name.startswith('Window_Mullion'):ob.location+=radial*.16

    # Move each complete bay assembly clear of wood, then build real supports.
    for idx in range(4):
        parent=bpy.data.objects.get('Treehouse_Bay_%02d'%idx)
        a=math.atan2(parent.location.y,parent.location.x);radial=Vector((math.cos(a),math.sin(a),0));base_z=parent.location.z
        old_radius=math.hypot(parent.location.x,parent.location.y);radius=6.6 if idx==3 else 5.75
        parent.location.x=radius*radial.x;parent.location.y=radius*radial.y
        remove(bpy.data.objects.get('Bay_Wall_%02d'%idx))
        for ob in list(parent.children):
            if ob.name.startswith('Bay_Brace_'):remove(ob)
        wallparts=[]
        specs=[('Left',(-1.245,0,1.225),(.16,1.8,2.55)),('Right',(1.245,0,1.225),(.16,1.8,2.55)),
               ('BackLeft',(-.94,.82,1.225),(.77,.16,2.55)),('BackRight',(.94,.82,1.225),(.77,.16,2.55)),
               ('BackLintel',(0,.82,2.36),(1.11,.16,.28)),
               ('FrontLeft',(-1.03,-.82,1.225),(.59,.16,2.55)),('FrontRight',(1.03,-.82,1.225),(.59,.16,2.55)),
               ('FrontLintel',(0,-.82,2.36),(1.48,.16,.28))]
        for label,loc,size in specs:wallparts.append(box('V3_Bay_%02d_Wall_%s'%(idx,label),loc,size,house,'Wall_Cream',parent))
        floor=box('V3_Bay_%02d_Real_Floor'%idx,(0,0,-.065),(2.65,1.8,.20),house,'Wood_Warm',parent)
        glass=bpy.data.objects.get('Bay_Window_%02d'%idx)
        if glass:glass.location.z=1.15;glass.dimensions=(1.35,.09,2.10)
        verticals=sorted([o for o in parent.children if o.name.startswith('Bay_Window_Frame_')],key=lambda o:o.location.x)
        for o in verticals:o.location.z=1.15;o.dimensions=(.09,.12,2.22)
        rails=sorted([o for o in parent.children if o.name.startswith('Bay_Window_Rail_')],key=lambda o:o.location.z)
        for o,z in zip(rails,[.08,1.15,2.23]):o.location.z=z
        roof=bpy.data.objects.get('Bay_Roof_%02d'%idx);tested=wallparts+[roof,floor]
        adjustment=0
        for attempt in range(14):
            bpy.context.view_layer.update();intersections=[]
            for ob in tested:
                if bvh(ob).overlap(wood_bvh):intersections.append(ob.name)
            if not intersections:break
            radius+=.15;adjustment+=.15;parent.location.x=radius*radial.x;parent.location.y=radius*radial.y
        bpy.context.view_layer.update()
        # A short back passage and a deck collar visibly meet the trunk.
        rear=radius-3.72
        box('V3_Bay_%02d_Connector_Floor'%idx,(0,(.75+rear)/2,-.078),(1.12,rear-.75,.22),house,'Wood_Warm',parent)
        for side in (-1,1):
            box('V3_Bay_%02d_Connector_Cheek_%d'%(idx,side),(side*.61,(.83+rear)/2,1.08),(.13,max(.1,rear-.83),2.26),house,'Wood_Edge',parent)
            tube('V3_Bay_%02d_Anchored_Brace_%d'%(idx,side),[(side*.93,rear+.12,-1.95),(side*.93,-1.32,-.28)],[.14,.14],house,'Wood_Warm',parent)
            tube('V3_Bay_%02d_Side_Handrail_%d'%(idx,side),[(side*1.45,-1.68,.80),(side*1.45,-.86,.80)],[.065,.065],house,'Wood_Warm',parent)
            tube('V3_Bay_%02d_Side_Post_%d'%(idx,side),[(side*1.45,-.88,-.04),(side*1.45,-.88,.80)],[.055,.055],house,'Wood_Light',parent)
            box('V3_Bay_%02d_Tree_Anchor_%d'%(idx,side),(side*.93,rear+.08,-1.85),(.35,.42,.58),house,'Wood_Edge',parent)
        box('V3_Bay_%02d_Connector_Lintel'%idx,(0,(.83+rear)/2,2.23),(1.35,max(.1,rear-.83),.16),house,'Wood_Warm',parent)
        remaining=[ob.name for ob in tested if bvh(ob).overlap(wood_bvh)]
        report['bay_clearance'].append({'bay':idx,'old_radial_center_m':old_radius,'new_radial_center_m':radius,'adaptive_outward_shift_m':adjustment,'wall_roof_floor_surface_intersections_with_wood':remaining,'support':'two anchored diagonal timber braces, trunk bearing pads, rear passage and side rails','upper_room_scope':'small hollow bay shell; upper circulation is not represented as an official floor plan'})

    # Re-anchor surface ridges so they do not hang in front of windows or wood.
    old_flutes=[o for o in list(col.objects) if o.name.startswith('Bark_Flute_')]
    generated=0
    for old in old_flutes:
        raw=[old.matrix_world@Vector(p.co[:3]) for sp in old.data.splines for p in sp.points];segments=[];current=[]
        for p in raw:
            a=math.atan2(p.y,p.x);exclude=p.z>11.3 or (abs(p.x)<1.95 and p.y<0 and p.z<4.9)
            for wa in window_angles:
                da=abs((a-wa+math.pi)%math.tau-math.pi)
                if da<.24 and abs(p.z-3.2)<1.04:exclude=True
            direction=Vector((math.cos(a),math.sin(a),0));hit,normal,_,_=wood_bvh.ray_cast(direction*8+Vector((0,0,p.z)),-direction,12)
            if exclude or hit is None or hit.dot(direction)<2.8 or hit.dot(direction)>6.5:
                if len(current)>=3:segments.append(current)
                current=[];continue
            current.append(tuple(hit+normal*.012))
        if len(current)>=3:segments.append(current)
        material=old.data.materials[0].name if old.data.materials else 'Bark_Ridge'
        for k,points in enumerate(segments):
            radii=[min(1,.14+min(i,len(points)-1-i)*.34) for i in range(len(points))]
            curve('V3_'+old.name+'_%d'%k,points,.038,col,material,radii);generated+=1
        remove(old)
    for old in [o for o in col.objects if o.name.startswith('Bark_Knot_') and o.type=='CURVE']:
        inv=old.matrix_world.inverted();old.data.bevel_depth=.035;old.data.use_fill_caps=True
        for sp in old.data.splines:
            for point in sp.points:
                p=old.matrix_world@Vector(point.co[:3]);direction=Vector((p.x,p.y,0)).normalized()
                hit,normal,_,_=wood_bvh.ray_cast(direction*8+Vector((0,0,p.z)),-direction,12)
                if hit:point.co=(*(inv@(hit+normal*.009)),1)
    report['operations'].append({'bark_ridge_segments_projected_to_actual_surface':generated,'bark_relief_depth_m':.038,'window_frame_mullions':'placed in front of glazing on actual exterior surface'})
    report['issues_addressed'] += ['Four bay walls/roofs cut into the trunk; two bay roofs intersected primary branches.',
        'Old bay diagonal braces ended in free space instead of bearing on the trunk.',
        'The inward swinging arched entrance door intersected the wall and root 08.',
        'Surface bark curves crossed openings or floated away from the trunk.']
    return report
