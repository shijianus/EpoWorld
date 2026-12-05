"""Targeted interior layout data from the current loaded scene; never saves it."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector

root=Path(bpy.data.filepath).resolve().parent
out=root/'reports'/'v3';out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene;scene.frame_set(1)
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()

def bounds(obj):
    ev=obj.evaluated_get(dg)
    if ev.type not in ('MESH','CURVE'):return None
    points=[ev.matrix_world@Vector(c) for c in ev.bound_box]
    return [[round(min(v[i] for v in points),5) for i in range(3)],
            [round(max(v[i] for v in points),5) for i in range(3)]]

objects=[]
interior=bpy.data.collections.get('INTERIOR')
for obj in interior.all_objects:
    record={'name':obj.name,'type':obj.type,'location':list(obj.location),'rotation':list(obj.rotation_euler),
            'parent':obj.parent.name if obj.parent else None,'bbox':bounds(obj),'hidden_render':obj.hide_render,
            'materials':[slot.material.name if slot.material else None for slot in obj.material_slots]}
    if obj.type=='MESH':
        ev=obj.evaluated_get(dg)
        points=[ev.matrix_world@v.co for v in ev.data.vertices]
        record['radial_max_xy']=round(max((math.hypot(p.x,p.y) for p in points),default=0),5)
        record['vertex_min_z']=round(min((p.z for p in points),default=0),5)
        record['vertex_max_z']=round(max((p.z for p in points),default=0),5)
    objects.append(record)
door=[]
for obj in scene.objects:
    if obj.name.startswith(('Door_','Entry_','Window_')) or obj.name=='SkyTree_MainTrunk_Hollow':
        door.append({'name':obj.name,'type':obj.type,'bbox':bounds(obj),'parent':obj.parent.name if obj.parent else None})
route=[];fp=bpy.data.objects['FP_Start']
for frame in range(5001,6801,12):
    scene.frame_set(frame);m=fp.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
    p=m.translation
    if math.hypot(p.x,p.y)<10:route.append({'frame':frame,'xyz':[round(v,5) for v in p]})
payload={'source':bpy.data.filepath,'frame_for_geometry':1,'interior_objects':objects,'entrance_and_windows':door,
         'camera_route_near_tree':route,'scope':'Current scene data for the requested interior interference repair; no master save.'}
(out/'interior_layout_before.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf8')
for obj in objects:
    if obj['name'].startswith(('Desk_','Stool_','Sofa_','Bookcase_','Tea_Table','Rug_','V2_Interior_')):
        print('INTERIOR '+json.dumps(obj,ensure_ascii=False),flush=True)
print('ROUTE_NEAR_ROOM '+json.dumps([p for p in route if p['xyz'][1]>-5.5],ensure_ascii=False),flush=True)
print('INTERIOR_SNAPSHOT_WRITTEN '+str(out/'interior_layout_before.json'),flush=True)
