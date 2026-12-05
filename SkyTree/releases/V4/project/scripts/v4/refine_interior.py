"""V4 coherent interior reconstruction, applied to the loaded final V3 scene.

Call ``apply()`` or ``apply(bpy)``.  This module never saves the Master.
It rebuilds INTERIOR, plus the explicitly authorised shared door/Window00
interface: two old TREEHOUSE inner reveals become part of one Boolean-united
INTERIOR solid.  Outer frame/glass, tree, canopy, terrain and ENV controls are
unchanged.  New room design is an authorised project design extension, not an
asserted official floor plan.
"""
from __future__ import annotations
import bpy
import bmesh
import json
import math
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

VERSION = "V4_Interior_Layers_2026-12-01"
FLOOR = 0.625
CAVITY_R = 3.62
WALL_IN = 3.48
WALL_OUT = 3.60
WINDOW_ANGLES = [-.30*math.pi, -.77*math.pi, .05*math.pi, .82*math.pi]
ENTRY_LANE = ((-.6, -6.05, .695), (.6, -.9, 2.55))
TEA_CENTER = (-.35, .75)


def _surface(obj, dg):
    if obj.type not in {'MESH','CURVE','SURFACE','FONT'} or obj.hide_render:
        return None
    ev=obj.evaluated_get(dg)
    mesh=ev.to_mesh(preserve_all_data_layers=False,depsgraph=dg)
    try:
        if mesh is None or not mesh.vertices:return None
        mesh.calc_loop_triangles()
        vertices=[ev.matrix_world@v.co for v in mesh.vertices]
        triangles=[tuple(t.vertices) for t in mesh.loop_triangles]
        return {'name':obj.name,'vertices':vertices,'triangles':triangles,
                'bbox':(tuple(min(p[i] for p in vertices) for i in range(3)),tuple(max(p[i] for p in vertices) for i in range(3))),
                'radius':max(math.hypot(v.x,v.y) for v in vertices),
                'bvh':BVHTree.FromPolygons(vertices,triangles,all_triangles=True)}
    finally:ev.to_mesh_clear()


def _collect(objects):
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    result={}
    for ob in objects:
        surface=_surface(ob,graph)
        if surface:result[ob.name]=surface
    return result


def _bounds(surface):
    return {'bbox_m':[[round(x,6) for x in p] for p in surface['bbox']],
            'max_radius_xy_m':round(surface['radius'],6),
            'evaluated_vertices':len(surface['vertices'])}


def _overlap(a,b):
    return all(a[0][i]<=b[1][i] and b[0][i]<=a[1][i] for i in range(3))


def _clip_box(points,minimum,maximum):
    poly=list(points)
    for axis in range(3):
        for bound,sign in ((minimum[axis],1),(maximum[axis],-1)):
            if not poly:return False
            out=[];prev=poly[-1];pd=sign*(prev[axis]-bound)
            for p in poly:
                d=sign*(p[axis]-bound)
                if (d>=0)!=(pd>=0):out.append(prev.lerp(p,pd/(pd-d)))
                if d>=0:out.append(p)
                prev,pd=p,d
            poly=out
    return bool(poly)


def _crossings(surfaces,names_a,names_b):
    result=[]
    for a in names_a:
        for b in names_b:
            if a==b or a not in surfaces or b not in surfaces:continue
            sa,sb=surfaces[a],surfaces[b]
            if _overlap(sa['bbox'],sb['bbox']):
                hits=sa['bvh'].overlap(sb['bvh'])
                if hits:result.append({'a':a,'b':b,'surface_triangle_pairs':len(hits)})
    return result


def _spout_frame_observation(ob):
    if not ob or ob.type!='MESH' or len(ob.data.vertices)!=90:return None
    verts=[ob.matrix_world@v.co for v in ob.data.vertices]
    rings=[verts[i:i+10] for i in range(0,90,10)]
    vectors=[]
    for ring in rings:
        center=sum(ring,Vector())/len(ring)
        vectors.append((ring[0]-center).normalized())
    dots=[vectors[i].dot(vectors[i+1]) for i in range(len(vectors)-1)]
    return {'ring_count':len(rings),'minimum_adjacent_first_radius_dot':min(dots),
            'flipped_intervals':[i for i,d in enumerate(dots) if d<-.5],
            'interpretation':'Negative near-minus-one radius dot means adjacent generated tube rings reverse their angular frame.'}


def _before_data(objects):
    external=[o for o in bpy.context.scene.objects if (o.name.startswith('V3_Window_') and o.name.endswith('_Continuous_Reveal')) or o.name=='V3_Entry_Solid_Arch_Reveal']
    surfaces=_collect(objects+external)
    names=list(surfaces)
    staves=[n for n in names if n.startswith('Interior_Wall_Stave_')]
    old_windows=[n for n in names if n.startswith('V2_Interior_Window_')]
    sleeves=[o.name for o in external if o.name.startswith('V3_Window_')]
    rafters=[surfaces[n] for n in names if n.startswith('Ceiling_Rafter_')]
    ceiling=surfaces.get('Interior_Ceiling')
    upper_trim=surfaces.get('V2_Interior_Wall_Trim_4.96')
    return {
        'source':bpy.data.filepath,'scope':'Full room architecture, furnishings and read-only window interfaces.',
        'objects':{n:_bounds(s) for n,s in surfaces.items()},
        'old_stave_count':len(staves),
        'stave_to_window_crossings':_crossings(surfaces,staves,old_windows+sleeves),
        'old_window_to_new_sleeve_crossings':_crossings(surfaces,old_windows,sleeves),
        'existing_door_to_window_sleeve_crossings':_crossings(surfaces,['V3_Entry_Solid_Arch_Reveal'],sleeves),
        'ceiling_underside_z_m':ceiling['bbox'][0][2] if ceiling else None,
        'rafter_highest_z_m':max(s['bbox'][1][2] for s in rafters) if rafters else None,
        'rafter_to_ceiling_gap_m':ceiling['bbox'][0][2]-max(s['bbox'][1][2] for s in rafters) if ceiling and rafters else None,
        'rafter_max_radius_m':max(s['radius'] for s in rafters) if rafters else None,
        'upper_trim_bottom_z_m':upper_trim['bbox'][0][2] if upper_trim else None,
        'stave_highest_z_m':max(surfaces[n]['bbox'][1][2] for n in staves) if staves else None,
        'spout_generation_frame':_spout_frame_observation(bpy.data.objects.get('Teapot_Spout')),
        'unparented_objects':sum(o.parent is None for o in objects),
    }


class Builder:
    def __init__(self,collection):
        self.collection=collection;self.created=[];self.removed=[];self.modified=set();self.groups={}

    def delete(self,ob):
        if ob is not None:
            self.removed.append(ob.name);bpy.data.objects.remove(ob,do_unlink=True)

    def group(self,name,parent=None):
        ob=bpy.data.objects.new(name,None);self.collection.objects.link(ob)
        ob.empty_display_type='PLAIN_AXES';ob.empty_display_size=.25
        if parent:ob.parent=parent
        ob['V4_role']='editable_functional_group';self.created.append(ob.name);self.groups[name]=ob
        return ob

    def parent(self,ob,parent):
        world=ob.matrix_world.copy();ob.parent=parent;ob.matrix_world=world
        if ob.name not in self.created:self.modified.add(ob.name)

    def mesh(self,name,vertices,faces,material,group,role,smooth=False,reuse=None):
        mesh=bpy.data.meshes.new(name+'_Mesh')
        mesh.from_pydata(vertices,[],faces);mesh.update()
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        if material:mesh.materials.append(bpy.data.materials[material])
        if reuse:
            ob=reuse;ob.modifiers.clear();ob.data=mesh;ob.matrix_world=Matrix.Identity(4);self.modified.add(ob.name)
        else:
            ob=bpy.data.objects.new(name,mesh);self.collection.objects.link(ob);self.created.append(ob.name)
        if group:self.parent(ob,group)
        ob['V4_role']=role;ob['V4_design_evidence']='本项目设计扩充／工程重建，非影视官方尺寸或完整户型。'
        if smooth:
            for p in mesh.polygons:p.use_smooth=True
        return ob

    def bevel(self,ob,width=.01,segments=3):
        modifier=ob.modifiers.new('V4 crafted edge','BEVEL');modifier.width=width;modifier.segments=segments
        return ob

    def box(self,name,loc,dims,material,group,role,rotation=0,bevel=.012,reuse=None):
        x,y,z=[v/2 for v in dims]
        verts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        matrix=Matrix.Translation(Vector(loc))@Matrix.Rotation(rotation,4,'Z')
        ob=self.mesh(name,[tuple(matrix@Vector(v)) for v in verts],faces,material,group,role,reuse=reuse)
        if bevel:self.bevel(ob,min(bevel,min(dims)*.20))
        return ob

    def ring(self,name,inner,outer,z0,z1,material,group,role,n=192):
        vertices=[(r*math.cos(j*math.tau/n),r*math.sin(j*math.tau/n),z) for z,r in ((z0,inner),(z0,outer),(z1,inner),(z1,outer)) for j in range(n)]
        faces=[]
        for j in range(n):
            k=(j+1)%n
            faces.extend(((j,k,n+k,n+j),(2*n+j,3*n+j,3*n+k,2*n+k),(j,2*n+j,2*n+k,k),(n+j,n+k,3*n+k,3*n+j)))
        ob=self.mesh(name,vertices,faces,material,group,role)
        for p in ob.data.polygons:p.use_smooth=abs(p.normal.z)<.05
        return ob

    def cylinder(self,name,center,radius,depth,material,group,role,axis=(0,0,1),n=64,reuse=None):
        axis=Vector(axis).normalized();u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((1,0,0))).normalized();v=axis.cross(u)
        center=Vector(center);vertices=[]
        for side in (-1,1):
            for j in range(n):vertices.append(tuple(center+axis*(depth*.5*side)+radius*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n))))
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        ob=self.mesh(name,vertices,faces,material,group,role,reuse=reuse)
        for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
        return ob

    def curve(self,name,points,radius,material,group,role,cyclic=False,reuse=None):
        cu=bpy.data.curves.new(name+'_Curve','CURVE');cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=3;cu.use_fill_caps=True
        spline=cu.splines.new('POLY');spline.points.add(len(points)-1);spline.use_cyclic_u=cyclic
        for p,co in zip(spline.points,points):p.co=(*co,1)
        cu.materials.append(bpy.data.materials[material])
        if reuse:ob=reuse;ob.data=cu;ob.matrix_world=Matrix.Identity(4);self.modified.add(ob.name)
        else:ob=bpy.data.objects.new(name,cu);self.collection.objects.link(ob);self.created.append(ob.name)
        if group:self.parent(ob,group)
        ob['V4_role']=role
        return ob

    def cut(self,target,cutter):
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT')
        target.hide_set(False);target.select_set(True);bpy.context.view_layer.objects.active=target
        modifier=target.modifiers.new('V4 fitted opening','BOOLEAN');modifier.operation='DIFFERENCE';modifier.solver='EXACT';modifier.object=cutter
        bpy.ops.object.modifier_apply(modifier=modifier.name)

    def extrude_polygon(self,name,polygon,z0,z1,material,group,role):
        n=len(polygon);verts=[(x,y,z) for z in (z0,z1) for x,y in polygon]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        return self.mesh(name,verts,faces,material,group,role)


def _arch_outline(w,h,z0,n=64):
    r=w/2;spring=z0+h-r
    return [(-r,z0),(r,z0),(r,spring)]+[(r*math.cos(j*math.pi/n),spring+r*math.sin(j*math.pi/n)) for j in range(1,n+1)]


def _arch_solid(builder,name,w,h,z0,y0,y1):
    points=_arch_outline(w,h,z0);n=len(points)
    vertices=[(x,y,z) for y in (y0,y1) for x,z in points]
    faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
    return builder.mesh(name,vertices,faces,None,None,'temporary_cutter')


def _arch_frame(builder,group):
    inner=_arch_outline(2.82,3.82,FLOOR);outer=_arch_outline(3.18,4.00,FLOOR);n=len(inner)
    verts=[(x,y,z) for ring in (inner,outer) for y in (-3.10,-3.23) for x,z in ring]
    faces=[]
    # Leave the floor open: jambs terminate on the threshold, never cross it.
    for j in range(1,n):
        k=(j+1)%n
        faces.extend(((j,k,n+k,n+j),(2*n+j,3*n+j,3*n+k,2*n+k),(j,2*n+j,2*n+k,k),(n+j,n+k,3*n+k,3*n+j)))
    faces.extend(((0,n,3*n,2*n),(1,2*n+1,3*n+1,n+1)))
    ob=builder.mesh('V4_Entry_Interior_Casing',verts,faces,'Wood_Edge',group,'entry_casing')
    builder.bevel(ob,.008,2)
    ob['intended_contact']='Interior face is set back60mm to preserve a useful shared jamb beside Window00; inner width stays2.82m and floor stays clear. This frame becomes part of the boolean-unified interface.'
    return ob


def _shared_entry_window_joint(builder,group):
    """Real union of the one conflicting doorway/window junction, then recut.

    Root explicitly authorises replacement of these two retained TREEHOUSE
    interface objects.  Exterior frame, glazing and the tree are untouched.
    """
    names=['V3_Entry_Solid_Arch_Reveal','V3_Window_0_Continuous_Reveal',
           'V4_Entry_Interior_Casing','V4_Window_00_Fitted_Casing']
    parts=[bpy.data.objects[name] for name in names]
    original_surfaces=_collect(parts)
    crossing_pairs=_crossings(original_surfaces,[names[0],names[2]],[names[1],names[3]])
    source_materials={ob.name:ob.material_slots[0].material.name for ob in parts}
    dg=bpy.context.evaluated_depsgraph_get();ev=parts[0].evaluated_get(dg);mesh=ev.to_mesh()
    verts=[tuple(ev.matrix_world@v.co) for v in mesh.vertices]
    faces=[tuple(p.vertices) for p in mesh.polygons];ev.to_mesh_clear()
    joined=builder.mesh('V4_Shared_Entry_Window00_Joinery',verts,faces,source_materials[names[0]],group,'shared_door_window_joinery')
    for ob in parts[1:]:
        bpy.context.view_layer.update();bpy.ops.object.select_all(action='DESELECT')
        joined.select_set(True);bpy.context.view_layer.objects.active=joined
        mod=joined.modifiers.new('V4 exact shared timber union','BOOLEAN');mod.operation='UNION';mod.solver='EXACT';mod.object=ob
        bpy.ops.object.modifier_apply(modifier=mod.name)
    door_void=_arch_solid(builder,'_V4_TMP_Shared_Door_Clearance',2.82,3.82,FLOOR,-6.05,-2.70)
    builder.cut(joined,door_void);builder.delete(door_void)
    a=WINDOW_ANGLES[0];radial=Vector((math.cos(a),math.sin(a),0))
    window_void=builder.cylinder('_V4_TMP_Shared_Window_Clearance',radial*4.45+Vector((0,0,3.2)),.64,5.2,None,None,'temporary_cutter',axis=radial,n=96)
    builder.cut(joined,window_void);builder.delete(window_void)
    # Preserve each visible source material by nearest original surface; newly
    # cut concealed faces inherit the nearest timber rather than adding color.
    materials=list(dict.fromkeys(source_materials.values()))
    joined.data.materials.clear()
    for name in materials:joined.data.materials.append(bpy.data.materials[name])
    material_index={name:i for i,name in enumerate(materials)}
    for polygon in joined.data.polygons:
        nearest=None
        for name,surface in original_surfaces.items():
            hit,normal,index,distance=surface['bvh'].find_nearest(polygon.center)
            if hit is not None and (nearest is None or distance<nearest[0]):nearest=(distance,name)
        if nearest:polygon.material_index=material_index[source_materials[nearest[1]]]
    for ob in parts:builder.delete(ob)
    bm=bmesh.new();bm.from_mesh(joined.data)
    nonmanifold=sum(not edge.is_manifold for edge in bm.edges)
    unvisited=set(bm.verts);components=[]
    while unvisited:
        stack=[unvisited.pop()];count=0
        while stack:
            vertex=stack.pop();count+=1
            for edge in vertex.link_edges:
                other=edge.other_vert(vertex)
                if other in unvisited:unvisited.remove(other);stack.append(other)
        components.append(count)
    bm.free()
    bpy.context.view_layer.update();surface=_collect([joined])[joined.name]
    clear_rays=[]
    for x in (-1.20,-.60,0,.60,1.20):
        for z in (1.0,2.225,3.5):
            hit=surface['bvh'].ray_cast(Vector((x,-5.95,z)),Vector((0,1,0)),3.1)[0]
            clear_rays.append({'opening':'door','x':x,'z':z,'blocked_by_shared_joinery':hit is not None})
    tangent=Vector((-radial.y,radial.x,0))
    for t,z in ((0,3.2),(-.50,3.2),(.50,3.2),(0,2.70),(0,3.70)):
        origin=radial*3.20+tangent*t+Vector((0,0,z))
        hit=surface['bvh'].ray_cast(origin,radial,4.0)[0]
        clear_rays.append({'opening':'window00','tangent':t,'z':z,'blocked_by_shared_joinery':hit is not None})
    web=[]
    for i in range(321):
        z=2.56+1.28*i/320
        window_t=-math.sqrt(max(0,.64*.64-(z-3.2)**2))
        window_x=(window_t-tangent.y*(-3.10))/tangent.x
        door_x=1.41 if z<=3.035 else math.sqrt(max(0,1.41**2-(z-3.035)**2))
        web.append(window_x-door_x)
    joined['V4_joinery']='Exact Boolean UNION of four contacting wood volumes; original visible internal duplicates removed, both true openings re-cut.'
    joined['V4_preserved_external']='Outer window frame, glass, mullions, trunk geometry and their positions are unchanged.'
    initial_path=Path(__file__).resolve().parents[2]/'reports/v4/entry_window_joint_before_fix.json'
    initial=json.loads(initial_path.read_text(encoding='utf8'))['pairs'] if initial_path.exists() else None
    return {
        'id':'INTERIOR-04','problem':'Window00 and the doorway share an overlapping inner corner; the old V3 long reveals already intersected before the new trim.',
        'initial_diagnostic_pairs':initial,'current_parts_before_union_pairs':crossing_pairs,
        'operation':'Three exact Boolean UNION operations, then DIFFERENCE of the complete door and window clear apertures; not Object Join.',
        'replaced_interface_objects':names,'new_shared_object':joined.name,
        'authorised_scope_exception':'Two TREEHOUSE interior-interface objects are replaced by the shared INTERIOR solid; no outer tree/frame/glass edits.',
        'inner_door_casing_setback_m':.06,'door_clear_width_m':2.82,'door_clear_height_m':3.82,'window_clear_radius_m':.64,
        'jamb_web_at_inner_plane_y_minus3_10_minimum_x_width_m':round(min(web),6),
        'result_mesh_polygons':len(joined.data.polygons),'connected_vertex_components':components,
        'nonmanifold_edges':nonmanifold,'aperture_ray_samples':clear_rays,
        'aperture_blocked_sample_count':sum(row['blocked_by_shared_joinery'] for row in clear_rays),
        'interpretation':'The shared join is intentionally one connected volume; the observations concern this junction, not global scene collision freedom.'}


def _clip_polygon_y(polygon,limit,above):
    sign=1 if above else -1;result=[];previous=polygon[-1];pd=sign*(previous[1]-limit)
    for current in polygon:
        d=sign*(current[1]-limit)
        if (d>=0)!=(pd>=0):
            t=pd/(pd-d);result.append((previous[0]+(current[0]-previous[0])*t,limit))
        if d>=0:result.append(current)
        previous,pd=current,d
    return result


def _move_group(objects,matrix):
    selected={o.name for o in objects}
    for ob in objects:
        if ob.parent is None or ob.parent.name not in selected:ob.matrix_world=matrix@ob.matrix_world


def _bottom_top(objects):
    surfaces=_collect(objects)
    return min(s['bbox'][0][2] for s in surfaces.values()),max(s['bbox'][1][2] for s in surfaces.values())


def _flat_ended_leg(builder,name,bottom,top,r0,r1,group,reuse=None):
    n=24;vertices=[]
    for center,radius in ((Vector(bottom),r0),(Vector(top),r1)):
        for j in range(n):vertices.append(tuple(center+Vector((radius*math.cos(j*math.tau/n),radius*math.sin(j*math.tau/n),0))))
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
    ob=builder.mesh(name,vertices,faces,'Wood_Edge',group,'furniture_leg',reuse=reuse)
    for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
    return ob


def _new_spout(builder,body,group,old):
    center=body.matrix_world.translation.copy();n=32;steps=24
    controls=[Vector(p) for p in ((.14,0,-.04),(.25,0,-.025),(.36,0,.10),(.37,0,.17))]
    vertices=[];frames=[]
    for inside in (False,True):
        for i in range(steps+1):
            t=i/steps;u=1-t
            p=u**3*controls[0]+3*u*u*t*controls[1]+3*u*t*t*controls[2]+t**3*controls[3]+center
            axis=(3*u*u*(controls[1]-controls[0])+6*u*t*(controls[2]-controls[1])+3*t*t*(controls[3]-controls[2])).normalized()
            side=Vector((0,1,0));up=axis.cross(side).normalized()
            radius=.075*(1-t)+.039*t-(.012 if inside else 0)
            if not inside:frames.append(tuple(side))
            for j in range(n):vertices.append(tuple(p+radius*(side*math.cos(j*math.tau/n)+up*math.sin(j*math.tau/n))))
    faces=[];offset=(steps+1)*n
    for i in range(steps):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            faces.append((a,b,b+n,a+n));faces.append((offset+a,offset+a+n,offset+b+n,offset+b))
    for j in range(n):
        k=(j+1)%n;a=steps*n+j;b=steps*n+k
        faces.extend(((j,offset+j,offset+k,k),(a,b,offset+b,offset+a)))
    ob=builder.mesh('Teapot_Spout',vertices,faces,'Ceramic',group,'teapot_hollow_spout',smooth=True,reuse=old)
    ob['V4_detail']='Continuous fixed-binormal sweep, 12 mm wall thickness and open mouth; replaces the old angular-frame reversal.'
    return {'segments':steps,'radial_sides':n,'wall_thickness_m':.012,'frame_reversals':0}


def _contact(item,support):
    bottom=item['bbox'][0][2];points=[p for p in item['vertices'] if p.z<=bottom+.00005];gaps=[]
    for p in points:
        hit,normal,face,distance=support['bvh'].ray_cast(p+Vector((0,0,.03)),Vector((0,0,-1)),.30)
        if hit is not None:gaps.append(p.z-hit.z)
    return {'object':item['name'],'support':support['name'],'samples':len(points),'supported_samples':len(gaps),
            'gap_range_m':[round(min(gaps),6),round(max(gaps),6)] if gaps else None,
            'contact_observed':bool(gaps and min(abs(v) for v in gaps)<.0006)}


def _combine(surfaces,names,label):
    verts=[];faces=[]
    for n in names:
        if n not in surfaces:continue
        s=surfaces[n];off=len(verts);verts.extend(s['vertices']);faces.extend(tuple(v+off for v in face) for face in s['triangles'])
    return {'name':label,'bvh':BVHTree.FromPolygons(verts,faces,all_triangles=True)} if verts else None


def _after_data(collection):
    surfaces=_collect(list(collection.all_objects))
    names=list(surfaces)
    furniture=[n for n in names if n.startswith(('Sofa_','Tea_Table_','Teapot_','Tea_Saucer','V2_Interior_Hollow_Teacup_',
                                                 'V2_Interior_Cup_','V2_Interior_Tea_Surface_','Bookcase_','Book_',
                                                 'Desk_','Stool_','Paper_On_Desk','V3_Interior_Sofa_Foot_'))]
    walls=[n for n in names if n.startswith(('V4_Wall_','V4_Wainscot_','V4_Baseboard','V4_Chair_Rail','V4_Window_','V4_Entry_Interior','V4_Pilaster_','V4_Shared_'))]
    corridor=[]
    for n,s in surfaces.items():
        if _overlap(s['bbox'],ENTRY_LANE):
            hits=sum(_clip_box([s['vertices'][i] for i in face],*ENTRY_LANE) for face in s['triangles'])
            if hits:corridor.append({'object':n,'clipped_triangles':hits})
    contacts=[]
    floor=_combine(surfaces,[n for n in names if n.startswith('V4_Floor_Plank_')], 'V4_floor_actual_surfaces')
    for n in names:
        if n.startswith(('V3_Interior_Sofa_Foot_','Bookcase_Side','Desk_Leg','Stool_Leg')) and floor:contacts.append(_contact(surfaces[n],floor))
        if n.startswith('Tea_Table_Leg'):contacts.append(_contact(surfaces[n],surfaces['Rug_Oval']))
    for n,support in [('Teapot_Body','Tea_Table_Top'),('Tea_Saucer','Tea_Table_Top'),('Tea_Saucer.001','Tea_Table_Top'),
                      ('V2_Interior_Hollow_Teacup_00','Tea_Saucer'),('V2_Interior_Hollow_Teacup_01','Tea_Saucer.001')]:
        if n in surfaces and support in surfaces:contacts.append(_contact(surfaces[n],surfaces[support]))
    for n in names:
        if n.startswith('Book_'):
            row=int(n.split('_')[1]);shelf='Bookcase_Shelf'+('.%03d'%row if row else '')
            contacts.append(_contact(surfaces[n],surfaces[shelf]))
    table_right=max(surfaces[n]['bbox'][1][0] for n in names if n.startswith(('Tea_Table_','V2_Interior_Tea_Table_Rim')))
    writing_left=min(surfaces[n]['bbox'][0][0] for n in names if n.startswith(('Desk_','Stool_')))
    family_names={
        'seating':[n for n in names if n.startswith(('Sofa_','V3_Interior_Sofa_Foot_','V2_Interior_Cushion_Seam_'))],
        'tea':[n for n in names if n.startswith(('Tea_Table_','Teapot_','Tea_Saucer','V2_Interior_Tea_','V2_Interior_Hollow_Teacup_','V2_Interior_Cup_'))],
        'writing':[n for n in names if n.startswith(('Desk_','Stool_','Paper_On_Desk','V4_Desk_'))],
        'books':[n for n in names if n.startswith(('Bookcase_','Book_','V2_Interior_Book_Foil_'))],
    }
    family_crossings=[]
    families=list(family_names)
    for i,first in enumerate(families):
        for second in families[i+1:]:
            family_crossings.extend(_crossings(surfaces,family_names[first],family_names[second]))
    return {
        'measurement_method':'Evaluated surfaces including modifiers/curves, BVH crossing triangles, exact triangle-to-lane clipping and support ray samples.',
        'objects':{n:_bounds(s) for n,s in surfaces.items()},
        'furniture_vs_architecture_crossings':_crossings(surfaces,furniture,walls),
        'different_use_zone_furniture_crossings':family_crossings,
        'entry_lane_box_m':[list(v) for v in ENTRY_LANE],'entry_lane_surface_intersections':corridor,
        'right_passage_conservative_bbox_width_m':round(writing_left-table_right,6),
        'right_passage_note':'Measured in the default layout with the independent stool group tucked under the desk; pulling it out for sitting changes the passage.',
        'support_contacts':contacts,
        'semantic_join_note':'Walls, mouldings, reveals, bearing rings, floor substrate and joinery intentionally meet or embed at designed contacts. This report does not claim the entire room has zero mesh intersections.',
    }


def apply(bpy_module=None,report_path=None):
    scene=bpy.context.scene
    if scene.get('V4_Interior_Refinement')==VERSION:
        if 'V4_Shared_Entry_Window00_Joinery' not in bpy.data.objects:
            raise RuntimeError('This is the earlier V4 interior without the shared interface. Re-run from the clean V3 checkpoint; do not stack the reconstruction on an applied scene.')
        return {'version':VERSION,'status':'already_applied','master_saved_by_module':False}
    frame,subframe=scene.frame_current,scene.frame_subframe
    scene.frame_set(1)
    collection=bpy.data.collections.get('INTERIOR')
    if collection is None:raise RuntimeError('The loaded V3 project must contain INTERIOR.')
    original=list(collection.all_objects)
    original_names=[o.name for o in original]
    before=_before_data(original)
    builder=Builder(collection)
    assembly=builder.group('V4_INT_Room_Assembly')
    floor_group=builder.group('V4_INT_Floor_and_Entry',assembly)
    wall_group=builder.group('V4_INT_Walls_and_Windows',assembly)
    ceiling_group=builder.group('V4_INT_Ceiling_Structure',assembly)
    sofa_group=builder.group('V4_INT_Seating',assembly)
    tea_group=builder.group('V4_INT_Tea_Table',assembly)
    service_group=builder.group('V4_INT_Tea_Service',tea_group)
    desk_group=builder.group('V4_INT_Writing_Desk',assembly)
    stool_group=builder.group('V4_INT_Stool_Tucked',assembly)
    book_group=builder.group('V4_INT_Bookcase',assembly)
    lamp_group=builder.group('V4_INT_Lighting',assembly)
    decor_group=builder.group('V4_INT_Decor',assembly)
    stool_group['usage']='Default parked under the desk to keep the right circulation route clear. Move this group outward when arranging a seated pose.'

    # Remove only the incoherent interior finish layers, never outer tree wood.
    replace_prefixes=('Floor_Plank_','Interior_Wall_Stave_','V2_Interior_Window_Reveal_',
                      'V2_Interior_Window_Ledge_','V2_Interior_Wall_Trim_', 'Ceiling_Rafter_')
    for ob in original:
        if ob.name.startswith(replace_prefixes) or ob.name in {'Interior_Ceiling','Pendant_Stem','Pendant_Shade'}:builder.delete(ob)
    foundation=bpy.data.objects.get('Interior_Foundation')
    if foundation:builder.parent(foundation,floor_group);foundation['V4_role']='floor_substrate'

    # Flush, accurately circular planks: narrower bevel/groove, real substrate.
    circle=[(3.59*math.cos(j*math.tau/256),3.59*math.sin(j*math.tau/256)) for j in range(256)]
    threshold_cut=builder.box('_V4_TMP_Threshold_Seat',(0,-4.60,.62),(2.704,3.164,.7),None,None,'temporary_cutter',bevel=0)
    floor_panels=[]
    for i in range(24):
        low=-3.6+i*.30+.0015;high=low+.297
        polygon=_clip_polygon_y(circle,low,True)
        if polygon:polygon=_clip_polygon_y(polygon,high,False)
        if len(polygon)<3:continue
        ob=builder.extrude_polygon('V4_Floor_Plank_%02d'%i,polygon,.500,FLOOR,
                                  'Wood_Light' if i%5 else 'Wood_Warm',floor_group,'floor_panel')
        if low<-3.018:builder.cut(ob,threshold_cut)
        builder.bevel(ob,.0025,2);floor_panels.append(ob.name)
    builder.delete(threshold_cut)
    threshold=builder.box('V4_Entry_Finish_Threshold',(0,(-5.74-3.02)/2,.6125),(2.70,2.72,.025),
                          'Wood_Warm',floor_group,'threshold_finish',bevel=.002)
    threshold['intended_contact']='Finish is seated into the existing V3 landing; top z=.625. New floor planks are cut around its inner end to avoid coplanar overlap.'
    _arch_frame(builder,floor_group)

    # One lined room with framed openings and distinct vertical finish zones.
    entry_cut=_arch_solid(builder,'_V4_TMP_Doorway',3.19,4.01,FLOOR-.002,-6.1,-2.60)
    wall=builder.ring('V4_Wall_Continuous_Lining',WALL_IN,WALL_OUT,FLOOR,5.82,'Wall_Cream',wall_group,'wall_shell')
    wainscot=builder.ring('V4_Wainscot_Panels',3.445,3.485,.79,1.60,'Wood_Warm',wall_group,'wainscot')
    base=builder.ring('V4_Baseboard',3.39,3.495,FLOOR,.82,'Wood_Edge',wall_group,'baseboard')
    chair=builder.ring('V4_Chair_Rail',3.405,3.495,1.565,1.69,'Wood_Light',wall_group,'chair_rail')
    for ob in (wall,wainscot,base,chair):builder.cut(ob,entry_cut)
    builder.delete(entry_cut)
    window_groups=[]
    for i,a in enumerate(WINDOW_ANGLES):
        radial=Vector((math.cos(a),math.sin(a),0));tangent=Vector((-radial.y,radial.x,0));up=Vector((0,0,1))
        cutter=builder.cylinder('_V4_TMP_Window',radial*4+up*3.2,.65,3.0,None,None,'temporary_cutter',axis=radial,n=96)
        builder.cut(wall,cutter);builder.delete(cutter)
        group=builder.group('V4_INT_Window_%02d'%i,wall_group);window_groups.append(group.name)
        verts=[];faces=[];n=96
        for distance,rx,rz in ((3.31,.64,.64),(3.40,.64,.64),(3.31,.79,.84),(3.40,.79,.84)):
            for j in range(n):
                t=j*math.tau/n;verts.append(tuple(radial*distance+tangent*(rx*math.cos(t))+up*(3.2+rz*math.sin(t))))
        for j in range(n):
            k=(j+1)%n
            faces.extend(((j,k,n+k,n+j),(2*n+j,3*n+j,3*n+k,2*n+k),(j,2*n+j,2*n+k,k),(n+j,n+k,3*n+k,3*n+j)))
        casing=builder.mesh('V4_Window_%02d_Fitted_Casing'%i,verts,faces,'Wood_Light',group,'window_casing')
        builder.bevel(casing,.006,2)
        # Full circular casing and retained sleeve both end at z2.36; the sill
        # is placed below that extremum rather than crossing their lower arcs.
        sill_poly=[tuple((radial*3.05+tangent*(-.86))[:2]),tuple((radial*3.05+tangent*.86)[:2])]
        for j in range(17):
            t=.86-1.72*j/16;d=math.sqrt(3.57**2-t*t);p=radial*d+tangent*t;sill_poly.append((p.x,p.y))
        sill=builder.extrude_polygon('V4_Window_%02d_Seated_Sill'%i,sill_poly,2.24,2.36,'Wood_Light',group,'window_sill')
        builder.bevel(sill,.012,3)
        casing['intended_contact']='Rear collar meets retained V3 sleeve exactly at radial plane3.40, without duplicate visible inner tube surfaces. Full circular lower arc ends at sill topz2.36.'
        sill['intended_contact']='Sill is a solid shelf seated into curved lining; top2.36 touches the outer frame lowest point and stays below the clear aperture bottom2.56.'
    shared_joint=_shared_entry_window_joint(builder,wall_group)
    # Lower broad panels have sparse seams, not full-height battens crossing windows.
    for i in range(22):
        a=i*math.tau/22
        if math.sin(a)<-.865:continue
        builder.box('V4_Wainscot_Seam_%02d'%i,(3.445*math.cos(a),3.445*math.sin(a),1.20),
                    (.028,.016,.74),'Wood_Edge',wall_group,'wainscot_joint',rotation=a,bevel=.003)
    for i,a in enumerate((-.3925,1.3665,3.22)):
        builder.box('V4_Pilaster_%02d'%i,(3.43*math.cos(a),3.43*math.sin(a),(5.57+.78)/2),
                    (.14,.18,5.57-.78),'Wood_Edge',wall_group,'bearing_pilaster',rotation=a,bevel=.012)

    # A complete bearing ring, center boss and ceiling-supported beams.
    ceiling=builder.cylinder('V4_Ceiling_Panel',(0,0,(5.82+6.04)/2),3.59,.22,'Wood_Warm',ceiling_group,'ceiling_panel',n=128)
    ring=builder.ring('V4_Ceiling_Bearing_Ring',3.30,3.60,5.56,5.86,'Wood_Edge',ceiling_group,'bearing_ring')
    boss=builder.cylinder('V4_Ceiling_Central_Boss',(0,0,5.70),.62,.28,'Wood_Edge',ceiling_group,'central_boss',n=64)
    for i in range(8):
        a=i*math.tau/8;start=.55;end=3.50
        beam=builder.box('V4_Ceiling_Beam_%02d'%i,((start+end)/2*math.cos(a),(start+end)/2*math.sin(a),5.70),
                         (end-start,.16,.24),'Wood_Light',ceiling_group,'ceiling_beam',rotation=a,bevel=.008)
        beam['intended_contact']='Upper face meets ceiling underside z5.82; radial ends seat into central boss and perimeter bearing ring.'
    builder.cylinder('V4_Pendant_Ceiling_Rosette',(0,0,5.54),.16,.08,'Gold_Brass',lamp_group,'lamp_mount',n=48)
    builder.cylinder('V4_Pendant_Stem',(0,0,(4.64+5.54)/2),.025,5.54-4.64,'Gold_Brass',lamp_group,'lamp_stem',n=24)
    # Open, thick bell shade instead of a closed flattened sphere.
    profile=[(.065,4.66),(.12,4.60),(.24,4.47),(.42,4.31),(.43,4.28),(.404,4.28),(.395,4.31),(.218,4.47),(.098,4.60),(.044,4.66)]
    verts=[(r*math.cos(j*math.tau/64),r*math.sin(j*math.tau/64),z) for r,z in profile for j in range(64)]
    faces=[]
    for i in range(len(profile)):
        nxt=(i+1)%len(profile)
        for j in range(64):faces.append((i*64+j,i*64+(j+1)%64,nxt*64+(j+1)%64,nxt*64+j))
    builder.mesh('V4_Pendant_Hollow_Shade',verts,faces,'Glass_Warm',lamp_group,'hollow_lamp_shade',smooth=True)
    for light_name in ('Interior_Ceiling_Light','Interior_Window_Fill'):
        ob=bpy.data.objects.get(light_name)
        if ob:
            if light_name=='Interior_Ceiling_Light':ob.location=(0,0,4.23)
            builder.parent(ob,lamp_group);builder.modified.add(ob.name)

    # Preserve sound furnishings, correcting human-scale support/use relations.
    remaining=[bpy.data.objects[name] for name in original_names if name in bpy.data.objects]
    sofa=[o for o in remaining if o.name.startswith(('Sofa_','V2_Interior_Cushion_Seam_','V3_Interior_Sofa_Foot_'))]
    matrix=Matrix.Translation(Vector((0,0,FLOOR)))@Matrix.Diagonal(Vector((1,1,.70,1)))@Matrix.Translation(Vector((0,0,-FLOOR)))
    _move_group(sofa,matrix)
    for ob in sofa:builder.parent(ob,sofa_group);builder.modified.add(ob.name)

    # The tea table belongs to the sofa, leaving entry-to-stop and right routes open.
    old_center=Vector((1.65,-1.25,0));new_center=Vector((*TEA_CENTER,0))
    old_top=bpy.data.objects['Tea_Table_Top'];old_top_z=_bottom_top([old_top])[1];new_top=FLOOR+.45
    tabletop=builder.cylinder('Tea_Table_Top',(*TEA_CENTER,new_top-.065),.65,.13,'Wood_Light',tea_group,'tea_table_top',n=80,reuse=old_top)
    builder.bevel(tabletop,.012,3)
    rim=bpy.data.objects.get('V2_Interior_Tea_Table_Rim')
    builder.curve('V2_Interior_Tea_Table_Rim',[(TEA_CENTER[0]+.636*math.cos(j*math.tau/96),TEA_CENTER[1]+.636*math.sin(j*math.tau/96),new_top-.006) for j in range(96)],
                  .012,'Wood_Edge',tea_group,'tea_table_rim',cyclic=True,reuse=rim)
    rugs=[o for o in remaining if o.name.startswith(('Rug_Oval','Rug_Woven_Border'))]
    rug_matrix=Matrix.Translation(new_center)@Matrix.Diagonal(Vector((1.0/1.05,1.15/1.13,1,1)))@Matrix.Translation(-old_center)
    _move_group(rugs,rug_matrix)
    for ob in rugs:builder.parent(ob,tea_group);builder.modified.add(ob.name)
    rug_top=_bottom_top([bpy.data.objects['Rug_Oval']])[1]
    for i,a in enumerate((0,math.tau/3,math.tau*2/3)):
        name='Tea_Table_Leg'+('.%03d'%i if i else '')
        _flat_ended_leg(builder,name,(TEA_CENTER[0]+.46*math.cos(a),TEA_CENTER[1]+.46*math.sin(a),rug_top),
                       (TEA_CENTER[0]+.35*math.cos(a),TEA_CENTER[1]+.35*math.sin(a),new_top-.10),.050,.045,tea_group,reuse=bpy.data.objects[name])
    service_sets=[([o for o in remaining if o.name.startswith('Teapot_')],bpy.data.objects['Teapot_Body'].matrix_world.translation.copy())]
    for i,suffix in enumerate(('', '.001')):
        names=['Tea_Saucer'+suffix]+['V2_Interior_'+part+'_%02d'%i for part in ('Hollow_Teacup','Tea_Surface','Cup_Handle','Cup_Gold_Rim')]
        members=[bpy.data.objects[n] for n in names if n in bpy.data.objects]
        service_sets.append((members,bpy.data.objects['Tea_Saucer'+suffix].matrix_world.translation.copy()))
    for members,origin in service_sets:
        target=new_center+Vector(((origin.x-old_center.x)*.75,(origin.y-old_center.y)*.75,0))
        delta=Vector((target.x-origin.x,target.y-origin.y,new_top-old_top_z))
        _move_group(members,Matrix.Translation(delta))
        for ob in members:builder.parent(ob,service_group);builder.modified.add(ob.name)
    bpy.context.view_layer.update()
    pot=bpy.data.objects['Teapot_Body'];spout_details=_new_spout(builder,pot,service_group,bpy.data.objects['Teapot_Spout'])
    c=pot.matrix_world.translation
    builder.curve('Teapot_Handle',[(c.x-.17+.20*math.cos(j*math.tau/64),c.y,c.z+.16*math.sin(j*math.tau/64)) for j in range(64)],
                  .027,'Ceramic',service_group,'teapot_handle',cyclic=True,reuse=bpy.data.objects['Teapot_Handle'])

    desk_top=bpy.data.objects['Desk_Top'];desk_angle=math.radians(20);center=Vector((2.55*math.cos(desk_angle),2.55*math.sin(desk_angle),0))
    desk_top_target=FLOOR+.76;desk_shift=desk_top_target-_bottom_top([desk_top])[1]
    desk_members=[o for o in remaining if o.name.startswith(('Desk_Top','Paper_On_Desk'))]
    _move_group(desk_members,Matrix.Translation(Vector((0,0,desk_shift))))
    for ob in desk_members:builder.parent(ob,desk_group);builder.modified.add(ob.name)
    for ob in [o for o in remaining if o.name.startswith('Desk_Leg')]:
        xy=ob.matrix_world.translation
        builder.box(ob.name,(xy.x,xy.y,(FLOOR+1.285)/2),(.12,.12,1.285-FLOOR),'Wood_Edge',desk_group,'desk_leg',rotation=desk_angle,reuse=ob)
    radial=Vector((math.cos(desk_angle),math.sin(desk_angle),0));tangent=Vector((-radial.y,radial.x,0))
    drawer_center=center+radial*.30+Vector((0,0,1.205))
    builder.box('Desk_Drawer',drawer_center,(.55,1.20,.12),'Wood_Warm',desk_group,'rear_shallow_drawer',rotation=desk_angle,reuse=bpy.data.objects['Desk_Drawer'])
    for side in (-1,1):
        builder.box('V4_Desk_Side_Apron_%d'%side,center+tangent*(side*.69)+Vector((0,0,1.22)),(1.08,.07,.09),
                    'Wood_Edge',desk_group,'desk_apron',rotation=desk_angle,bevel=.01)
    handle_center=center+radial*.005+Vector((0,0,1.205))
    builder.cylinder('V4_Desk_Drawer_Handle',handle_center,.035,.045,'Gold_Brass',desk_group,'drawer_handle',axis=radial,n=24)
    stool_center=radial*2.12
    stool_seat=bpy.data.objects['Desk_Stool_Seat']
    builder.cylinder('Desk_Stool_Seat',(stool_center.x,stool_center.y,FLOOR+.45-.06),.36,.12,'Wood_Warm',stool_group,'stool_seat',n=64,reuse=stool_seat)
    builder.bevel(stool_seat,.015,3)
    for i,a in enumerate((0,math.tau/3,2*math.tau/3)):
        name='Stool_Leg'+('.%03d'%i if i else '')
        _flat_ended_leg(builder,name,(stool_center.x+.26*math.cos(a),stool_center.y+.26*math.sin(a),FLOOR),
                       (stool_center.x+.23*math.cos(a),stool_center.y+.23*math.sin(a),FLOOR+.45-.09),.045,.040,stool_group,reuse=bpy.data.objects[name])
    for ob in remaining:
        if ob.name.startswith(('Bookcase_','Book_')):builder.parent(ob,book_group)
        # Book foil children deliberately keep their book parent.
    bpy.context.view_layer.update()

    # A small grounded layer of authored household detail above the bookcase.
    # Clock mount is explicit; no floating framed decoration on the wall.
    builder.box('V4_Clock_Mount',(0,3.46,4.46),(.25,.08,.36),'Wood_Edge',decor_group,'decoration_mount',bevel=.01)
    builder.cylinder('V4_Clock_Frame',(0,3.36,4.46),.36,.16,'Wood_Edge',decor_group,'wall_clock',axis=(0,1,0),n=96)
    builder.cylinder('V4_Clock_Dial',(0,3.271,4.46),.295,.018,'Ceramic',decor_group,'clock_dial',axis=(0,1,0),n=96)
    for i in range(12):
        a=i*math.tau/12;x=.251*math.sin(a);z=4.46+.251*math.cos(a)
        builder.cylinder('V4_Clock_Marker_%02d'%i,(x,3.258,z),.012,.012,'Gold_Brass',decor_group,'clock_marker',axis=(0,1,0),n=16)
    builder.curve('V4_Clock_Hand_Hour',[(0,3.246,4.46),(.13,3.246,4.52)],.012,'Wood_Edge',decor_group,'clock_hand')
    builder.curve('V4_Clock_Hand_Minute',[(0,3.239,4.46),(-.12,3.239,4.27)],.009,'Wood_Edge',decor_group,'clock_hand')
    builder.cylinder('V4_Clock_Pin',(0,3.245,4.46),.026,.070,'Gold_Brass',decor_group,'clock_pin',axis=(0,1,0),n=24)
    # A compact potted sprig sits directly on the top shelf, far from windows.
    shelf=bpy.data.objects['Bookcase_Shelf.004'];plant_z=_bottom_top([shelf])[1];plant_center=(-.98,2.68)
    pot_profile=[(.11,0),(.15,.22),(.127,.22),(.090,.035)]
    verts=[(plant_center[0]+r*math.cos(j*math.tau/40),plant_center[1]+r*math.sin(j*math.tau/40),plant_z+z) for r,z in pot_profile for j in range(40)]
    faces=[]
    for i in range(len(pot_profile)):
        nxt=(i+1)%len(pot_profile)
        for j in range(40):faces.append((i*40+j,i*40+(j+1)%40,nxt*40+(j+1)%40,nxt*40+j))
    builder.mesh('V4_Bookcase_Plant_Pot',verts,faces,'Ceramic',decor_group,'potted_plant_pot',smooth=True)
    builder.cylinder('V4_Bookcase_Plant_Soil',(plant_center[0],plant_center[1],plant_z+.182),.12,.02,'Ground_Dirt',decor_group,'plant_soil',n=40)
    for i in range(5):
        a=i*2.399;tip=Vector((plant_center[0]+.18*math.cos(a),plant_center[1]+.18*math.sin(a),plant_z+.38+.035*(i%3)))
        start=Vector((plant_center[0],plant_center[1],plant_z+.18));mid=start.lerp(tip,.65)+Vector((0,0,.07))
        builder.curve('V4_Bookcase_Plant_Stem_%02d'%i,[start,mid,tip],.009,'Wood_Edge',decor_group,'plant_stem')
        u=Vector((math.cos(a),math.sin(a),.20)).normalized();v=Vector((-math.sin(a),math.cos(a),0));leaf_mid=tip+u*.05
        verts=[tuple(tip-u*.04),tuple(leaf_mid+v*.05),tuple(tip+u*.14),tuple(leaf_mid-v*.05),tuple(leaf_mid+Vector((0,0,.018))),tuple(leaf_mid-Vector((0,0,.007)))]
        faces=[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)]
        builder.mesh('V4_Bookcase_Plant_Leaf_%02d'%i,verts,faces,'Fabric_Green',decor_group,'authored_solid_leaf',smooth=True)

    bpy.context.view_layer.update()
    after=_after_data(collection)
    issues=[
        {'id':'INT-01','problem':'Untrimmed full-height staves and obsolete V2 window ornament crossed the V3 window sleeves.',
         'before_stave_window_pairs':len(before['stave_to_window_crossings']),'before_old_window_sleeve_pairs':len(before['old_window_to_new_sleeve_crossings']),
         'repair':'Remove old staves/rings/sills; create one true wall shell, four cut apertures, collars butt-joined to retained sleeves and lower sills below the complete circular frame.'},
        {'id':'INT-02','problem':'Ceiling beams did not bear on the ceiling or a perimeter structure.',
         'before_ceiling_gap_m':before['rafter_to_ceiling_gap_m'],'before_beam_end_radius_m':before['rafter_max_radius_m'],
         'repair':'Eight beams meet ceiling underside z5.82 and seat into a 3.30–3.60m bearing ring and central boss. Three pilasters connect base and crown.'},
        {'id':'INT-03','problem':'Old top trim hung above the staves; the room had no consistent lower/middle/upper finish hierarchy.',
         'before_stave_top_z_m':before['stave_highest_z_m'],'before_trim_bottom_z_m':before['upper_trim_bottom_z_m'],
         'repair':'Short wainscot z.79–1.60, base z.625–.82, chair rail z1.565–1.69, upper lining, structural crown z5.56–5.86.'},
        {'id':'INT-04','problem':'Deep narrow plank grooves and overlapping entry finish obscured floor/threshold construction.',
         'repair':'Circular clipped boards with3mm nominal gaps and2.5mm bevels, seated substrate and a separately fitted flush threshold.'},
        {'id':'INT-05','problem':'Tea table was remote from sofa; old stool narrowed the proposed right circulation route.',
         'repair':'Sofa seat height .511m, tea table diameter1.30m/topheight.45m at(-.35,.75), stool stored under desk, original FP stop retained.',
         'right_passage_default_m':after['right_passage_conservative_bbox_width_m']},
        {'id':'INT-06','problem':'Large full-depth under-desk box blocked believable knee/storage space.',
         'repair':'Desktop .76m abovefloor, shallow rear drawer and narrow side aprons, .45m stool seat with explicit tucked position.'},
        {'id':'INT-07','problem':'Original teapot sweep changed its section reference near vertical, twisting the spout mesh.',
         'before':before['spout_generation_frame'],'repair':spout_details},
        {'id':'INT-08','problem':'Most architectural/furniture objects had no meaningful assembly hierarchy.',
         'before_unparented_objects':before['unparented_objects'],'repair':'Editable room, floor/entry, wall/window, ceiling, seating, tea service, desk, stool, bookcase, lighting and decoration groups; book foils retain book parents.'},
    ]
    issues.append(shared_joint)
    report={'version':VERSION,'source_blend':bpy.data.filepath,'status':'applied_to_loaded_scene','master_saved_by_module':False,
            'scope':'Complete INTERIOR layers plus the explicitly authorised replacement of the two old door/Window00 inner interface meshes by shared joinery. No outer tree, outer window frame, glazing, canopy or terrain edits.',
            'evidence_level':'本项目设计扩充／工程重建；家具色彩沿用现有影视风格转译，新增完整室内层次不宣称官方户型。',
            'room_constraints':{'cavity_radius_m':CAVITY_R,'floor_top_z_m':FLOOR,'wall_inner_radius_m':WALL_IN,
                                'door_clear_width_m':2.82,'door_arch_height_m':3.82,'eye_height_m':1.6,'indoor_eye_z_m':2.225,
                                'existing_camera_endpoint_xy_m':[0,-.9],'entry_lane_width_m':1.2},
            'issues':issues,'before':before,'after':after,'created_objects':[n for n in builder.created if n in bpy.data.objects],
            'removed_objects':[n for n in builder.removed if not n.startswith('_V4_TMP_')],
            'modified_preserved_objects':sorted(builder.modified),'functional_groups':list(builder.groups),
            'old_layers_replaced':['narrow deep-grooved floor boards','full-height independent wall staves','V2 window loops and ledges',
                                   'two detached circumferential trims','unsupported radial round rafters','closed ellipsoid pendant shade'],
            'new_layers':['substrate-supported circular planks and fitted threshold','one apertured inner shell','base/wainscot/chair-rail zones',
                          'butt-joined circular inner window collars and lowered solid sills','door interior casing','bearing ring/central boss/eight ceiling beams',
                          'connected hollow pendant','usable conversation area and parked desk stool','small mounted clock and shelf-supported plant'],
            'intended_contacts':[
                'Foundation/planks and threshold/retained landing use shallow supporting embed, with no coplanar duplicate finished floor.',
                'Base, chair rail, pilasters and crown overlap the backing lining at concealed joinery, rather than remaining detached.',
                'Window collars meet retained V3 sleeves at radial plane3.40 without overlapping visible inner tube surfaces; sill topz2.36 lies below the complete circular frame.',
                'Door and Window00 are one actual Boolean-united solid at their shared jamb, followed by fresh cuts of both openings; the two obsolete crossing interface solids are removed.',
                'Beam ends seat in crown and center boss; beam upper surfaces meet ceiling underside. Lamp mount meets the boss.',
                'Furniture timber joints, compressed cushions, cup handles, teapot body-spout root and foliage/stems deliberately connect.',
                'Clock mount bears on the wall; small plant pot sits on the top shelf. These are design extensions.'
            ],
            'limits':['The report distinguishes intended joints from inappropriate collisions; it is not a claim of globally disjoint geometry.',
                      'Default right passage assumes stool parked under the desk; user edits can alter this.',
                      'Native first-person camera keys and ENV controls are unchanged. Walk/Fly is still viewport navigation, not a game collision controller.'],
            'shared_entry_window_joint':shared_joint,
            'read_only_external_dependencies':['SkyTree_MainTrunk_Hollow cavity r3.62','V3_Entry_Connected_Landing',
                                               'all exterior window frames, glass and mullions','V3_Window_1_Continuous_Reveal','V3_Window_2_Continuous_Reveal','V3_Window_3_Continuous_Reveal']}
    scene['V4_Interior_Refinement']=VERSION
    scene['V4_Interior_Design']='Coherent living space; doorway and default camera path retained. Authorised project design extension.'
    if report_path is None:report_path=Path(__file__).resolve().parents[2]/'reports/v4/interior_refinement.json'
    report_path=Path(report_path);report_path.parent.mkdir(parents=True,exist_ok=True)
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    scene.frame_set(frame,subframe=subframe)
    return report


if __name__=='__main__':
    result=apply()
    print('V4_INTERIOR_REFINED '+json.dumps({'version':result['version'],'status':result['status'],'master_saved_by_module':False},ensure_ascii=False),flush=True)
