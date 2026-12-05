"""Fit all four round windows against actual wood, with continuous reveals.

The final close view exposed a partly buried lower frame. Sample the whole
frame perimeter, place a complete planar assembly clear of it, and connect
the aperture back to the room with a solid timber sleeve. Existing colors stay.
"""
import math
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

def apply(bpy):
    scene=bpy.context.scene
    scene.frame_set(1)
    house=bpy.data.collections['TREEHOUSE']
    wood=bpy.data.objects['SkyTree_MainTrunk_Hollow']
    bpy.context.view_layer.update()
    ev=wood.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    bvh=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
    ev.to_mesh_clear()
    up=Vector((0,0,1));rows=[]

    def mesh_object(name,verts,faces,material):
        old=bpy.data.objects.get(name)
        if old:bpy.data.objects.remove(old,do_unlink=True)
        data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
        data.materials.append(bpy.data.materials[material])
        ob=bpy.data.objects.new(name,data);house.objects.link(ob)
        return ob

    def beam(name,a,b,r):
        a=Vector(a);b=Vector(b);axis=(b-a).normalized()
        u=axis.cross(up if abs(axis.z)<.9 else Vector((1,0,0))).normalized();v=axis.cross(u);verts=[];faces=[];n=12
        for p in (a,b):
            for j in range(n):verts.append(tuple(p+r*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n))))
        for j in range(n):faces.append((j,(j+1)%n,(j+1)%n+n,j+n))
        faces += [tuple(reversed(range(n))),tuple(range(n,2*n))]
        ob=mesh_object(name,verts,faces,'Wood_Light')
        for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
        return ob

    for i,a in enumerate([-.30*math.pi,-.77*math.pi,.05*math.pi,.82*math.pi]):
        radial=Vector((math.cos(a),math.sin(a),0));tangent=Vector((-radial.y,radial.x,0))
        radii=[]
        for j in range(96):
            angle=j*math.tau/96
            for rx,rz in ((.75,.8),(.86,.91)):
                offset=tangent*(rx*math.cos(angle))+up*(3.2+rz*math.sin(angle))
                hit=bvh.ray_cast(radial*10+offset,-radial,12)[0]
                if hit:radii.append(hit.dot(radial))
        front=max(radii)+.135
        old_glass=bpy.data.objects['Window_Glazing_%d'%i]
        old_radius=old_glass.matrix_world.translation.dot(radial)
        frame=bpy.data.objects['Window_Round_Frame_%d'%i]
        frame.matrix_world=Matrix.Identity(4);frame.data.splines.clear()
        spline=frame.data.splines.new('POLY');spline.points.add(63);spline.use_cyclic_u=True
        for j,p in enumerate(spline.points):
            angle=j*math.tau/64;co=radial*front+tangent*(.75*math.cos(angle))+up*(3.2+.8*math.sin(angle));p.co=(*co,1)
        frame.data.bevel_depth=.105;frame.data.use_fill_caps=True
        old_glass.location=radial*(front-.055)+up*3.2
        for p in old_glass.data.polygons:p.use_smooth=len(p.vertices)==4
        # Front and back ring are joined into a capped thick wall sleeve.
        verts=[];faces=[];n=64;back=3.40
        for distance,rx,rz in ((back,.64,.64),(front-.075,.64,.64),(back,.79,.84),(front-.075,.79,.84)):
            for j in range(n):
                angle=j*math.tau/n;verts.append(tuple(radial*distance+tangent*(rx*math.cos(angle))+up*(3.2+rz*math.sin(angle))))
        for j in range(n):
            k=(j+1)%n
            faces += [(j,k,n+k,n+j),(2*n+j,3*n+j,3*n+k,2*n+k),(j,2*n+j,2*n+k,k),(n+j,n+k,3*n+k,3*n+j)]
        sleeve=mesh_object('V3_Window_%d_Continuous_Reveal'%i,verts,faces,'Wood_Warm')
        sleeve['connection']='Solid reveal spans room aperture to complete exterior frame; embedded timber-to-wood contact is intentional.'
        for ob in list(house.objects):
            if ob.name.startswith('Window_Mullion_%d'%i):bpy.data.objects.remove(ob,do_unlink=True)
        center=radial*(front+.014)+up*3.2
        beam('Window_Mullion_%d'%i,center-tangent*.665,center+tangent*.665,.042)
        beam('Window_Mullion_%d.001'%i,center-up*.712,center+up*.712,.042)
        rows.append({'window':i,'old_glazing_radial_m':round(old_radius,5),'new_frame_radial_m':round(front,5),
                     'surface_sampling_rays':192,'frame_back_clearance_m':.03,'reveal_back_radial_m':back,
                     'continuous_frame':True,'flat_glass_caps':True})
    return {'scope':'Four exterior round windows and their connection to the room',
            'issue':'The lower part of a round frame was still buried in uneven bark in the actual close view.',
            'materials_changed':False,'windows':rows,'new_solid_reveals':4,
            'evidence_level':'空间推定 / 本项目制作；窗位及配色不变。'}

