"""Locate the reported triangular fragment at the entry-floor interface."""
import bpy,importlib.util,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('v4_interior',root/'scripts/v4/refine_interior.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
scene=bpy.context.scene;scene.frame_set(1)
data=bpy.data.cameras.new('Entry_Fragment_Location_Camera');data.lens=20
camera=bpy.data.objects.new('Entry_Fragment_Location_Camera',data);scene.collection.objects.link(camera)
camera.location=(.2,1.6,2.225);camera.rotation_euler=(Vector((0,-4,2.50))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=1000;scene.render.resolution_y=760;scene.render.resolution_percentage=100
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
objects=list(bpy.data.collections['INTERIOR'].all_objects)
objects += [ob for ob in scene.objects if ob.name=='SkyTree_MainTrunk_Hollow' or ob.name.startswith(('V3_Window_','Window_Round_Frame_','Window_Glazing_','Window_Mullion_','V3_Entry_'))]
surfaces=m._collect(objects)
inverse_projection=camera.calc_matrix_camera(dg,x=1000,y=760).inverted()
rays=[]
for x in (475,525,575,610,650,690):
    for y in (530,550,575,600,625,650,700,730):
        local=inverse_projection@Vector((2*x/1000-1,1-2*y/760,-1,1));local/=local.w
        point=camera.matrix_world@Vector(local[:3]);origin=camera.matrix_world.translation;direction=(point-origin).normalized()
        hits=[]
        for name,s in surfaces.items():
            hit,normal,index,distance=s['bvh'].ray_cast(origin,direction,50)
            if hit is not None:hits.append((distance,name,hit,normal,index))
        if hits:
            distance,name,hit,normal,index=min(hits,key=lambda row:row[0]);s=surfaces[name]
            tri=[s['vertices'][i] for i in s['triangles'][index]]
            rays.append({'pixel':[x,y],'object':name,'hit':list(hit),'normal':list(normal),
                         'triangle_index':index,'triangle_vertices':[list(v) for v in tri]})
shared=surfaces['V4_Shared_Entry_Window00_Joinery'];bad=[]
region=((-1.30,-5.9,.626),(1.30,-2.9,1.00))
for index,face in enumerate(shared['triangles']):
    tri=[shared['vertices'][i] for i in face]
    if m._clip_box(tri,*region):bad.append({'triangle_index':index,'vertices':[list(v) for v in tri]})
report={'source':bpy.data.filepath,'camera':{'location':list(camera.location),'target':[0,-4,2.50],'lens':20,'dimensions':[1000,760]},
        'rays':rays,'shared_triangles_above_entry_floor':bad,'target_region_m':[list(p) for p in region],'master_saved':False}
path=root/'reports/v4/entry_floor_fragment_diagnosis.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('ABOVE_ENTRY_FLOOR '+json.dumps(bad),flush=True)
for r in rays:
    if r['pixel'][0]==610 or (r['object'].startswith('V4_Shared') and r['hit'][2]<1.0):print('ENTRY_FLOOR_RAY '+json.dumps(r),flush=True)
