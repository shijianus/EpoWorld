"""Targeted V3 ground-layout repairs, applied to an already loaded Master.

Usage inside Blender:
    from repair_ground_layout import apply
    report = apply(bpy)

No file is saved, no renderer/camera is changed, and no root/house/interior
geometry is edited. Run after the structural/entry repair so the final root
and step surfaces are available as placement obstacles. Existing materials,
plant instances, seasonal drivers and assembly children are retained.

Observed source defects addressed here: 1155 grass roots floated 3.6–4.6cm;
the two entrance pots floated 1.8–4.0cm; bench/wheel supports did not follow
the slope; eight fence posts plus rails crossed the courtyard ring road;
Shrub_028 penetrated the flowerbed and Shrub_041 the ceramic entrance pot;
nine shrub crowns extended over actual road meshes. Counts below are read
from the actual loaded scene, not assumed from these source observations.
"""
import json
import math
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import bmesh

VERSION='v3-ground-layout-1'
ROAD_NAMES=('Road_Ring_Continuous','Road_Approach','Courtyard_Ring')
GARDEN_ROOTS=(
    'V2_Garden_Entrance_Planter_Group','V2_Garden_Entrance_Secondary_Planter',
    'V2_Garden_Left_Stone_Edge_Flowerbed','V2_Garden_Right_Accent_Flowerbed',
    'V2_Garden_Bench','V2_Garden_Gardening_Cart','V2_Garden_Mailbox',
    'V2_Garden_Path_Lantern_Left','V2_Garden_Path_Lantern_Right',
    'V2_Garden_Porch_Side_Lantern',
)


def _round(v):
    return [round(float(x),6) for x in v]


def _descendants(obj):
    result=[]
    for child in obj.children:
        result.append(child);result.extend(_descendants(child))
    return result


def _bounds(objects):
    points=[]
    for obj in objects:
        if obj.type not in {'MESH','CURVE','SURFACE','FONT'} or obj.hide_render:
            continue
        points.extend(obj.matrix_world@Vector(corner) for corner in obj.bound_box)
    if not points:return None
    return ([min(v[i] for v in points) for i in range(3)],
            [max(v[i] for v in points) for i in range(3)])


def _world_move(obj,delta):
    matrix=obj.matrix_world.copy();matrix.translation+=Vector(delta)
    obj.matrix_world=matrix


def _bvh(bpy,obj):
    deps=bpy.context.evaluated_depsgraph_get()
    evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
    try:
        vertices=[evaluated.matrix_world@v.co for v in mesh.vertices]
        polygons=[tuple(p.vertices) for p in mesh.polygons]
        return BVHTree.FromPolygons(vertices,polygons,all_triangles=False)
    finally:
        evaluated.to_mesh_clear()


def _mesh_vertices(bpy,obj):
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:return [evaluated.matrix_world@v.co for v in mesh.vertices]
    finally:evaluated.to_mesh_clear()


class Placement:
    def __init__(self,bpy):
        self.bpy=bpy
        self.ground=_bvh(bpy,bpy.data.objects['Terrain_Main'])
        self.roads=[];self.wood=[];self.obstacles=[]
        self.refresh()

    def z(self,x,y):
        location,normal,face,distance=self.ground.ray_cast(Vector((x,y,45)),Vector((0,0,-1)),90)
        return float(location.z) if location else None

    def refresh(self):
        self.bpy.context.view_layer.update()
        self.roads=[_bvh(self.bpy,self.bpy.data.objects[name]) for name in ROAD_NAMES
                    if self.bpy.data.objects.get(name)]
        self.wood=[]
        for obj in self.bpy.context.scene.objects:
            if obj.type not in {'MESH','CURVE'} or obj.hide_render:continue
            if obj.name.startswith(('Root_Buttress','SkyTree_MainTrunk_Hollow')):
                self.wood.append(_bvh(self.bpy,obj))
        self.obstacles=[]
        for name in GARDEN_ROOTS:
            root=self.bpy.data.objects.get(name)
            if root:
                bound=_bounds([root]+_descendants(root))
                if bound:self.obstacles.append((name,bound))
        for obj in self.bpy.context.scene.objects:
            if obj.name.startswith('Farmhouse_') and obj.type=='EMPTY':
                bound=_bounds(_descendants(obj))
                if bound:self.obstacles.append((obj.name,bound))
            elif obj.name.startswith('Courtyard_Picket'):
                bound=_bounds([obj])
                if bound:self.obstacles.append((obj.name,bound))

    def on_path(self,x,y):
        for tree in self.roads:
            location,normal,face,distance=tree.ray_cast(Vector((x,y,12)),Vector((0,0,-1)),40)
            if location is not None:return True
        return False

    def low_wood(self,x,y):
        height=self.z(x,y)
        if height is None:return True
        for tree in self.wood:
            location,normal,face,distance=tree.ray_cast(Vector((x,y,height+1.6)),Vector((0,0,-1)),2.0)
            if location is not None and location.z>height+.07:return True
        return False

    def clear(self,x,y,radius,margin=.12):
        if self.z(x,y) is None:return False
        radius+=margin
        # Explicit entry approach agreed with the structure owner. This also
        # keeps vegetation off the rebuilt stairs and landing, independently
        # of their final mesh/object names.
        if abs(x)<2.2+radius and -18-radius<y<-6+radius:return False
        if math.hypot(x,y)<6.35+radius:return False
        for _,(lo,hi) in self.obstacles:
            dx=max(lo[0]-x,0,x-hi[0]);dy=max(lo[1]-y,0,y-hi[1])
            if dx*dx+dy*dy<radius*radius:return False
        probes=[(x,y)]+[(x+radius*math.cos(i*math.pi/8),y+radius*math.sin(i*math.pi/8)) for i in range(16)]
        for px,py in probes:
            if self.on_path(px,py) or self.low_wood(px,py):return False
        return True

    def nearest(self,x,y,radius,limit):
        if self.clear(x,y,radius):return (x,y,0.0)
        # Stable closest-first search; no random redistribution on seasons.
        initial=math.atan2(y,x)
        steps=[.4,.8,1.2,1.7,2.3,3.0,3.8,4.7,5.7,6.8,8.0]
        for step in steps:
            if step>limit+1e-6:break
            offsets=[0,math.pi]+[k*math.pi/12 for k in range(1,24) if k!=12]
            for angle in offsets:
                px=x+step*math.cos(initial+angle)
                py=y+step*math.sin(initial+angle)
                if self.clear(px,py,radius):return (px,py,step)
        return None


def _tube_mesh(bpy,name,sections,radius,material,collection,parent=None):
    vertices=[];faces=[];sides=12
    for points in sections:
        points=[Vector(p) for p in points];offset=len(vertices)
        for index,point in enumerate(points):
            tangent=(points[min(index+1,len(points)-1)]-points[max(0,index-1)]).normalized()
            reference=Vector((0,0,1)) if abs(tangent.z)<.95 else Vector((1,0,0))
            u=tangent.cross(reference).normalized();v=tangent.cross(u).normalized()
            for i in range(sides):
                angle=2*math.pi*i/sides
                vertices.append(tuple(point+radius*(u*math.cos(angle)+v*math.sin(angle))))
        for j in range(len(points)-1):
            for i in range(sides):
                a=offset+j*sides+i;b=offset+j*sides+(i+1)%sides
                faces.append((a,b,b+sides,a+sides))
        faces.append(tuple(offset+i for i in reversed(range(sides))))
        faces.append(tuple(offset+(len(points)-1)*sides+i for i in range(sides)))
    mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(vertices,[],faces);mesh.update()
    if material:mesh.materials.append(material)
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
    if parent:obj.parent=parent
    for polygon in mesh.polygons:polygon.use_smooth=True
    obj['v3_reason']='Functional ground support / repaired assembly connection'
    return obj


def _repair_roads(bpy,placement,report):
    for name in ROAD_NAMES:
        obj=bpy.data.objects.get(name)
        if obj is None:continue
        mesh=obj.data.copy();mesh.name=name+'_V3_Grounded';obj.data=mesh
        inverse=obj.matrix_world.inverted();max_change=0.0
        for vertex in mesh.vertices:
            point=obj.matrix_world@vertex.co;height=placement.z(point.x,point.y)
            if height is None:continue
            change=height+.035-point.z
            max_change=max(max_change,abs(change));point.z+=change;vertex.co=inverse@point
        bm=bmesh.new();bm.from_mesh(mesh)
        normal_matrix=obj.matrix_world.to_3x3().inverted().transposed()
        down=[face for face in bm.faces if (normal_matrix@face.normal).z<0]
        bmesh.ops.reverse_faces(bm,faces=down);bm.to_mesh(mesh);bm.free();mesh.update()
        solid=obj.modifiers.get('V3_Road_Ground_Contact') or obj.modifiers.new('V3_Road_Ground_Contact','SOLIDIFY')
        solid.thickness=.065;solid.offset=-1.0;solid.use_even_offset=True
        report['roads'].append({'object':name,'upward_faces_corrected':len(down),
                               'max_surface_height_change_m':round(max_change,6),
                               'surface_above_actual_terrain_m':.035,'below_surface_thickness_m':.065,
                               'xy_layout_changed':False})
    bpy.context.view_layer.update()


def _repair_fences(bpy,placement,report):
    collection=bpy.data.collections.get('PROPS')
    tip_candidates=[o for o in bpy.context.scene.objects if o.name.startswith('Picket_Tip')]
    for side in (-1,1):
        posts=[bpy.data.objects.get('Courtyard_Picket_%d_%02d'%(side,i)) for i in range(13)]
        if not all(posts):
            report['unresolved'].append({'scope':'fence','side':side,'reason':'Expected source picket set incomplete'})
            continue
        placements=[]
        for index,post in enumerate(posts):
            old_world=post.matrix_world.copy();old_xy=old_world.translation.xy
            old_bound=_bounds([post]);old_bottom=old_bound[0][2]
            parts=[post]
            for tip in tip_candidates:
                bound=_bounds([tip])
                if bound:
                    cx=(bound[0][0]+bound[1][0])*.5;cy=(bound[0][1]+bound[1][1])*.5
                    if math.hypot(cx-old_xy.x,cy-old_xy.y)<.09:parts.append(tip)
            snow=bpy.data.objects.get('Snow_Fence_%d_%d'%(side,index))
            if snow:parts.append(snow)
            if index<3:
                x=side*(3.0+.05*index);y=-7.6-.45*index
            else:
                k=index-3;x=side*(3.65+.065*k);y=-13.3-.72*k
            z=placement.z(x,y)
            delta=Vector((x-old_xy.x,y-old_xy.y,z-.035-old_bottom))
            anchor=bpy.data.objects.new('V3_Fence_Picket_Assembly_%d_%02d'%(side,index),None)
            collection.objects.link(anchor);anchor.empty_display_size=.12
            # Identity parent first; each complete post/cap/snow group is moved
            # with one shared delta, retaining the source meshes and drivers.
            for part in parts:
                matrix=part.matrix_world.copy();part.parent=anchor;part.matrix_world=matrix
            anchor.location=delta
            placements.append((x,y,z))
            report['fences']['assemblies'].append({'post':post.name,'members':[p.name for p in parts],
                'world_delta':_round(delta),'new_xy':[round(x,4),round(y,4)]})
        original_rails=sorted([o for o in bpy.context.scene.objects
                              if o.name.startswith('Courtyard_Fence_Rail')
                              and o.matrix_world.translation.x*side>0],key=lambda o:o.matrix_world.translation.z)
        for level,old in enumerate(original_rails[:2]):
            height=(.36,.85)[level]
            sections=[[(x,y,z+height) for x,y,z in placements[:3]],
                      [(x,y,z+height) for x,y,z in placements[3:]]]
            material=old.data.materials[0] if old.data.materials else bpy.data.materials.get('Wood_Warm')
            temporary=_tube_mesh(bpy,'V3_Fence_Rail_Temporary',sections,.07,material,collection)
            old.data=temporary.data;old.matrix_world=Matrix.Identity(4)
            bpy.data.objects.remove(temporary,do_unlink=True)
            old['v3_reason']='Two supported rail sections leave the courtyard ring-road crossing open'
            report['fences']['rails'].append({'object':old.name,'sections':2,'height_above_ground_m':height})
    report['fences']['gate_open_y']=[-13.165,-8.635]
    report['fences']['preserved_pickets']=26
    bpy.context.view_layer.update()


def _support_points(bpy,components):
    points=[]
    for obj in components:
        vertices=_mesh_vertices(bpy,obj)
        if not vertices:continue
        bottom=min(v.z for v in vertices)
        points.extend(v for v in vertices if v.z<bottom+.006)
    return points


def _seat_assembly(bpy,root,components,placement,report,align=True):
    if root is None or not components:return
    before_matrix=root.matrix_world.copy();before_points=_support_points(bpy,components)
    before=[p.z-placement.z(p.x,p.y) for p in before_points if placement.z(p.x,p.y) is not None]
    center=root.matrix_world.translation
    if align:
        dx=(placement.z(center.x+.5,center.y)-placement.z(center.x-.5,center.y))
        dy=(placement.z(center.x,center.y+.5)-placement.z(center.x,center.y-.5))
        normal=Vector((-dx,-dy,1)).normalized()
        # The existing garden is gently sloped; cap any exceptional tilt so a
        # malformed terrain location cannot overturn a complete assembly.
        if normal.z>=math.cos(math.radians(7)):
            rotation=root.matrix_world.to_3x3();x=rotation.col[0].normalized()
            x=(x-normal*x.dot(normal)).normalized();y=normal.cross(x).normalized()
            scale=root.matrix_world.to_scale();new=Matrix((x,y,normal)).transposed().to_4x4()
            for axis in range(3):
                for row in range(3):new[row][axis]*=scale[axis]
            new.translation=center;root.matrix_world=new
            bpy.context.view_layer.update()
    points=_support_points(bpy,components)
    gaps=[p.z-placement.z(p.x,p.y) for p in points if placement.z(p.x,p.y) is not None]
    if gaps:
        correction=-max(gaps)-.004
        if abs(correction)<=.25:
            _world_move(root,(0,0,correction));bpy.context.view_layer.update()
        else:
            root.matrix_world=before_matrix
            report['unresolved'].append({'object':root.name,'reason':'Support correction exceeded bounded .25m','proposed_z':correction})
            return
    after_points=_support_points(bpy,components)
    after=[p.z-placement.z(p.x,p.y) for p in after_points if placement.z(p.x,p.y) is not None]
    report['assembly_support'].append({'assembly':root.name,'supports':[o.name for o in components],
        'before_support_gap_range_m':[round(min(before),6),round(max(before),6)],
        'after_support_gap_range_m':[round(min(after),6),round(max(after),6)],
        'world_translation_delta':_round(root.matrix_world.translation-before_matrix.translation),
        'whole_assembly_moved':True})


def _repair_garden_support(bpy,placement,report):
    # Keep the coordinated pair of pots outside the new 4-tread approach.
    main=bpy.data.objects.get('V2_Garden_Entrance_Planter_Group')
    secondary=bpy.data.objects.get('V2_Garden_Entrance_Secondary_Planter')
    if main and secondary:
        bound=_bounds(_descendants(main))
        if bound and bound[1][0]>-2.25:
            delta=max(-.8,-2.25-bound[1][0])
            for root in (main,secondary):_world_move(root,(delta,0,0))
            report['assembly_moves'].append({'assemblies':[main.name,secondary.name],
                'delta':[round(delta,6),0,0],'reason':'Preserve entrance corridor x +/-2.2m with both pots moved together'})
    cart=bpy.data.objects.get('V2_Garden_Gardening_Cart')
    if cart and not bpy.data.objects.get('V3_Cart_Front_Support'):
        collection=bpy.data.collections.get('PROPS_V2') or bpy.data.collections['PROPS']
        under=bpy.data.objects.get('V2_Garden_Cart_Underframe')
        material=under.data.materials[0] if under and under.data.materials else bpy.data.materials.get('Wood_Warm')
        leg=_tube_mesh(bpy,'V3_Cart_Front_Support',[
            [(.55,-.30,.40),(.66,-.30,.025)],[(.55,.30,.40),(.66,.30,.025)],
            [(.66,-.37,.025),(.66,.37,.025)]],.035,material,collection,parent=cart)
        report['added_supports'].append({'object':leg.name,'parent':cart.name,
            'reason':'Two-wheel parked cart needs a front stand; handles are not ground support'})
    bpy.context.view_layer.update()
    specs=[
        ('V2_Garden_Entrance_Planter_Group',['V2_Garden_Entrance_Hero_Pot_Ceramic_Wall']),
        ('V2_Garden_Entrance_Secondary_Planter',['V2_Garden_Entrance_Teal_Pot_Ceramic_Wall']),
        ('V2_Garden_Bench',[o.name for o in bpy.context.scene.objects if o.name.startswith('V2_Garden_Bench_Leg')]),
        ('V2_Garden_Gardening_Cart',[o.name for o in bpy.context.scene.objects if o.name.startswith('V2_Garden_Cart_Wheel_Tire')]+['V3_Cart_Front_Support']),
    ]
    for root_name,names in specs:
        root=bpy.data.objects.get(root_name)
        components=[bpy.data.objects[name] for name in names if bpy.data.objects.get(name)]
        _seat_assembly(bpy,root,components,placement,report,align=True)


def _support_farmhouses(bpy,placement,report):
    """A sloping field needs a foundation under a level assembled farmhouse."""
    for index in range(3):
        wall=bpy.data.objects.get('Farmhouse_Walls_%d'%index)
        root=bpy.data.objects.get('Farmhouse_%d'%index)
        if wall is None or root is None:continue
        local=[Vector(c) for c in wall.bound_box]
        xmin=min(v.x for v in local);xmax=max(v.x for v in local)
        ymin=min(v.y for v in local);ymax=max(v.y for v in local)
        zmin=min(v.z for v in local)
        corners=[wall.matrix_world@Vector((x,y,zmin))
                 for x,y in [(xmin,ymin),(xmax,ymin),(xmax,ymax),(xmin,ymax)]]
        gaps=[v.z-placement.z(v.x,v.y) for v in corners]
        if max(gaps)<.025 and min(gaps)>-.075:continue
        if max(abs(gap) for gap in gaps)>.5:
            report['unresolved'].append({'object':root.name,'reason':'Farmhouse foundation adjustment exceeds .5m'})
            continue
        vertices=[]
        inverse=root.matrix_world.inverted()
        expanded=[wall.matrix_world@Vector((x,y,zmin))
                  for x,y in [(xmin-.08,ymin-.08),(xmax+.08,ymin-.08),
                              (xmax+.08,ymax+.08),(xmin-.08,ymax+.08)]]
        for top in (False,True):
            for point in expanded:
                z=point.z+.04 if top else min(point.z-.08,placement.z(point.x,point.y)-.12)
                vertices.append(tuple(inverse@Vector((point.x,point.y,z))))
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        name='V3_Farmhouse_Foundation_%d'%index
        mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(vertices,[],faces);mesh.update()
        material=bpy.data.materials.get('Stone_Warm')
        if material:mesh.materials.append(material)
        obj=bpy.data.objects.new(name,mesh);bpy.data.collections['PROPS'].objects.link(obj);obj.parent=root
        obj['v3_reason']='Support level farmhouse walls above the actual sloping field; parented to the complete house'
        report['added_supports'].append({'object':name,'parent':root.name,
            'before_wall_base_ground_gap_range_m':[round(min(gaps),6),round(max(gaps),6)],
            'reason':'Foundation fills downhill air gap without tilting the assembled house'})
    bpy.context.view_layer.update()


def _repair_vegetation(bpy,placement,report):
    placement.refresh()
    shrubs=sorted([o for o in bpy.context.scene.objects if o.name.startswith('FoliagePivot_Shrub_')],key=lambda o:o.name)
    for root in shrubs:
        bound=_bounds(_descendants(root))
        if not bound:continue
        old=root.matrix_world.translation.copy()
        vertices=[]
        for child in _descendants(root):
            if child.type=='MESH' and not child.hide_render:
                vertices.extend(_mesh_vertices(bpy,child))
        radius=max(.65,max(math.hypot(v.x-old.x,v.y-old.y) for v in vertices))
        destination=placement.nearest(old.x,old.y,radius,8.0)
        if destination is None:
            report['unresolved'].append({'object':root.name,'reason':'No clear shrub placement within 8m'})
            continue
        x,y,distance=destination
        if distance>.001:
            height_old=placement.z(old.x,old.y);height_new=placement.z(x,y)
            delta=Vector((x-old.x,y-old.y,height_new-height_old))
            _world_move(root,delta)
            report['shrubs_relocated'].append({'object':root.name,'before':_round(old),
                'after':_round(root.matrix_world.translation),'distance_xy_m':round(distance,4),
                'whole_leaf_cluster_group_moved':True,'reason':'Road/entry/assembled-prop/low-root clearance'})
    bpy.context.view_layer.update()
    grass=sorted([o for o in bpy.context.scene.objects if o.name.startswith('Grass_') and o.type=='MESH'],key=lambda o:o.name)
    original_gaps=[]
    for obj in grass:
        old=obj.matrix_world.translation.copy();ground=placement.z(old.x,old.y)
        if ground is None:continue
        original_gaps.append(old.z-ground)
        bound=_bounds([obj])
        radius=min(.55,max(.16,max(bound[1][0]-bound[0][0],bound[1][1]-bound[0][1])*.5))
        destination=placement.nearest(old.x,old.y,radius,3.8)
        if destination is None:
            # A second, still bounded search avoids deleting a stable grass
            # instance merely because its nearby area is occupied by a prop.
            destination=placement.nearest(old.x,old.y,radius,5.7)
        if destination is None:
            report['unresolved'].append({'object':obj.name,'reason':'No clear grass position within 5.7m'})
            continue
        x,y,distance=destination;z=placement.z(x,y)-.008
        _world_move(obj,(x-old.x,y-old.y,z-old.z))
        if distance>.001:
            report['grass_relocated'].append({'object':obj.name,'before':_round(old),
                'after':_round(obj.matrix_world.translation),'distance_xy_m':round(distance,4)})
        report['grass_grounded_count']+=1
    if original_gaps:
        report['grass_original_origin_gap_range_m']=[round(min(original_gaps),6),round(max(original_gaps),6)]
    report['grass_new_origin_embed_m']=.008
    bpy.context.view_layer.update()


def apply(bpy):
    scene=bpy.context.scene
    if scene.get('V3_Ground_Layout_Repair')==VERSION:
        text=bpy.data.texts.get('V3_Ground_Layout_Report.json')
        return json.loads(text.as_string()) if text else {'version':VERSION,'already_applied':True}
    report={'version':VERSION,'source_blend':bpy.data.filepath,'source_frame':scene.frame_current,
            'scope':['PROPS','PROPS_V2','TERRAIN_PATHS'],
            'roads':[],'fences':{'assemblies':[],'rails':[]},'assembly_support':[],
            'assembly_moves':[],'added_supports':[],'shrubs_relocated':[],
            'grass_relocated':[],'grass_grounded_count':0,'unresolved':[],
            'preserved':['all material colors','tree/root geometry','house and interior geometry',
                         'camera animation','seasonal material and visibility drivers','stable plant meshes'],
            'method':'Targeted contact and placement repair using actual evaluated terrain/road/low-root meshes; no random regeneration',
            'master_saved_by_this_script':False}
    placement=Placement(bpy)
    _repair_roads(bpy,placement,report)
    _repair_fences(bpy,placement,report)
    _repair_garden_support(bpy,placement,report)
    _support_farmhouses(bpy,placement,report)
    _repair_vegetation(bpy,placement,report)
    scene['V3_Ground_Layout_Repair']=VERSION
    text=bpy.data.texts.get('V3_Ground_Layout_Report.json') or bpy.data.texts.new('V3_Ground_Layout_Report.json')
    text.clear();text.write(json.dumps(report,ensure_ascii=False,indent=2))
    return report
