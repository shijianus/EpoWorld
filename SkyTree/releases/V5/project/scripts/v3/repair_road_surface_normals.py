"""Repair the observed triangular shading/cut-throughs on the welded road.

apply(bpy) modifies only the current Road_Ring_Continuous mesh in memory.
No save, export, render, terrain/material/prop changes, or external packages.
Blender 4.3.2: merge 1e-5 m, remove degenerate XY faces, orient every top face
upward, discard the old split-normal layer, and make a fixed vertical 0.065 m
underside. The finished road uses no normal-driven Solidify displacement.
"""
import json
import bmesh

VERSION='v3-road-upright-explicit-thickness-1'
NAME='Road_Ring_Continuous'
DEPTH=.065


def apply(bpy):
    obj=bpy.data.objects[NAME]
    if obj.get('V3_Road_Surface_Cleanup')==VERSION:
        return json.loads(obj['V3_Road_Surface_Cleanup_Report'])
    old=obj.data
    before={'vertices':len(old.vertices),'polygons':len(old.polygons),
            'downward_faces':sum(p.normal.z<0 for p in old.polygons),
            'near_vertical_faces':sum(abs(p.normal.z)<.5 for p in old.polygons),
            'custom_normals':bool(old.has_custom_normals)}
    materials=list(old.materials)
    bm=bmesh.new();bm.from_mesh(old)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=1e-5)
    bm.normal_update()
    degenerate=[f for f in bm.faces if f.calc_area()<1e-10 or abs(f.normal.z)*f.calc_area()<1e-8]
    if degenerate:bmesh.ops.delete(bm,geom=degenerate,context='FACES')
    if bm.faces:bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.normal_update()
    for face in bm.faces:
        if face.normal.z<0:face.normal_flip()
    bm.normal_update()
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
    bm.verts.index_update();bm.faces.index_update()
    top_vertices=[tuple(v.co) for v in bm.verts]
    top_faces=[tuple(v.index for v in f.verts) for f in bm.faces]
    directed_boundary=[]
    for edge in bm.edges:
        if len(edge.link_faces)!=1:continue
        face=edge.link_faces[0]
        loop=next(l for l in face.loops if l.edge==edge)
        directed_boundary.append((loop.vert.index,loop.link_loop_next.vert.index))
    bm.free()
    n=len(top_vertices);f_count=len(top_faces)
    # Use world vertical even if a future editor transforms the road object.
    world_to_local=obj.matrix_world.to_3x3().inverted()
    from mathutils import Vector
    delta=world_to_local@Vector((0,0,-DEPTH))
    vertices=top_vertices+[tuple(Vector(p)+delta) for p in top_vertices]
    faces=top_faces+[tuple(v+n for v in reversed(face)) for face in top_faces]
    faces.extend((v,u,u+n,v+n) for u,v in directed_boundary)
    mesh=bpy.data.meshes.new('V3_Road_Welded_Upright_Vertical_Thickness')
    mesh.from_pydata(vertices,[],faces)
    for material in materials:mesh.materials.append(material)
    mesh.update()
    for polygon in mesh.polygons:polygon.use_smooth=polygon.index<2*f_count
    # Preserve a smooth top but keep vertical curb normals from contaminating
    # the broad road surface. No copied custom split normals are retained.
    boundary={tuple(sorted((u,v))) for u,v in directed_boundary}
    boundary.update(tuple(sorted((u+n,v+n))) for u,v in directed_boundary)
    sharp=mesh.attributes.get('sharp_edge') or mesh.attributes.new('sharp_edge','BOOLEAN','EDGE')
    for edge in mesh.edges:sharp.data[edge.index].value=tuple(sorted(edge.vertices)) in boundary
    mesh.update()
    obj.data=mesh
    for modifier in list(obj.modifiers):
        if modifier.type=='SOLIDIFY':obj.modifiers.remove(modifier)
    if old.users==0:bpy.data.meshes.remove(old)
    bpy.context.view_layer.update()
    tops=list(mesh.polygons)[:f_count]
    report={'version':VERSION,'object':NAME,'before':before,
            'merge_distance_m':1e-5,'removed_degenerate_faces':len(degenerate),
            'top_vertices':n,'top_polygons':f_count,'top_downward_faces':sum(p.normal.z<0 for p in tops),
            'top_min_normal_z':min(p.normal.z for p in tops),'result_vertices':len(mesh.vertices),
            'result_polygons':len(mesh.polygons),'outer_or_island_boundary_edges':len(directed_boundary),
            'thickness_method':'Explicit world-vertical downward vertices and boundary walls; no Solidify modifier.',
            'vertical_depth_m':DEPTH,'copied_custom_normals':False,
            'materials_changed':False,'terrain_or_props_changed':False}
    obj['V3_Road_Surface_Cleanup']=VERSION
    obj['V3_Road_Surface_Cleanup_Report']=json.dumps(report,ensure_ascii=False)
    return report


def attach_to_junction_report(bpy,report):
    """Apply this final correction and keep the overall road record accurate."""
    cleanup=apply(bpy)
    report.setdefault('union_topology_before_surface_cleanup',{
        'vertices':report.get('result_vertices'),'polygons':report.get('result_polygons')})
    report['version']='v3-road-junction-3-upright-vertical-thickness'
    report['surface_cleanup']=cleanup
    report['result_vertices']=cleanup['result_vertices']
    report['result_polygons']=cleanup['result_polygons']
    report['result_top_polygons']=cleanup['top_polygons']
    report['method']='Exact XY union of the three roads and circular entry apron; common ground-conforming top; merged and upward-oriented nondegenerate geometry; explicit world-vertical downward thickness with separated curb normals. No Solidify or retained custom split normals.'
    report['thickness_method']=cleanup['thickness_method']
    report['solidify_modifier_present']=False
    text=bpy.data.texts.get('V3_Road_Junction_Report.json') or bpy.data.texts.new('V3_Road_Junction_Report.json')
    text.clear();text.write(json.dumps(report,ensure_ascii=False,indent=2))
    return report
