"""Small native mesh constructors used by the V4 art-direction pass."""
import math
import bmesh
from mathutils import Vector, Matrix

def mesh(bpy,name,vs,fs,col,materials=(),indices=None,smooth=False,parent=None):
    me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(vs,[],fs);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    for m in materials:me.materials.append(bpy.data.materials[m] if isinstance(m,str) else m)
    for i,p in enumerate(me.polygons):
        p.use_smooth=smooth
        if indices:p.material_index=indices[i]
    ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.parent=parent
    ob['made_for_project']='SkyTree V4; original procedural geometry'
    return ob

def bevel(ob,width=.025,segments=2):
    m=ob.modifiers.new('Soft carpentry edges','BEVEL');m.width=width;m.segments=segments
    return ob

def box(bpy,name,loc,size,col,mat,parent=None,edge=.025):
    x,y,z=[v/2 for v in size]
    vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=mesh(bpy,name,vs,fs,col,[mat],parent=parent);o.location=loc
    if edge:bevel(o,min(edge,min(size)*.20))
    return o

def beam(bpy,name,a,b,width,depth,col,mat,parent=None):
    a=Vector(a);b=Vector(b);d=b-a
    o=box(bpy,name,(a+b)*.5,(width,depth,d.length),col,mat,parent,edge=min(width,depth)*.10)
    o.rotation_mode='QUATERNION';o.rotation_quaternion=d.to_track_quat('Z','Y');return o

def add_tube(vs,fs,mi,points,radii,material=0,sides=8):
    pts=[Vector(p) for p in points];off=len(vs);old_u=None
    for i,p in enumerate(pts):
        axis=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        if old_u is None: u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.94 else Vector((1,0,0))).normalized()
        else:
            u=old_u-axis*old_u.dot(axis)
            if u.length<.01:u=axis.cross(Vector((0,1,0)))
            u.normalize()
        v=axis.cross(u).normalized();old_u=u
        for j in range(sides):vs.append(tuple(p+radii[i]*(u*math.cos(j*math.tau/sides)+v*math.sin(j*math.tau/sides))))
    for i in range(len(pts)-1):
        for j in range(sides):
            a=off+i*sides+j;b=off+i*sides+(j+1)%sides;fs.append((a,b,b+sides,a+sides));mi.append(material)
    fs.extend([tuple(off+j for j in reversed(range(sides))),tuple(off+(len(pts)-1)*sides+j for j in range(sides))]);mi.extend([material,material])

def tube(bpy,name,points,radii,col,mat,parent=None,sides=10):
    vs=[];fs=[];mi=[];add_tube(vs,fs,mi,points,radii,0,sides)
    return mesh(bpy,name,vs,fs,col,[mat],smooth=True,parent=parent)

def arc_curve(bpy,name,points,radius,col,mat,parent=None):
    cu=bpy.data.curves.new(name+'_Curve','CURVE');cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=2;cu.use_fill_caps=True
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for p,c in zip(sp.points,points):p.co=(*c,1)
    ob=bpy.data.objects.new(name,cu);col.objects.link(ob);ob.parent=parent;cu.materials.append(bpy.data.materials[mat]);return ob

def world_bvh(bpy,ob):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    b=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons],epsilon=.0001);ev.to_mesh_clear();return b
