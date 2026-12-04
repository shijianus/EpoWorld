"""Read the existing geometry needed to author V5 runtime assets.

This is targeted analysis of the reported rendering load and navigation data;
it does not modify the Master or run an environment/reopen acceptance suite.
"""
import bpy,json,math
from pathlib import Path
from collections import defaultdict
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
out=ROOT/'reports/v5';out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
rows=[];groups=defaultdict(lambda:{'objects':0,'polygons':0})
for ob in scene.objects:
    if ob.type not in {'MESH','CURVE'}:continue
    pts=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
    row={'name':ob.name,'type':ob.type,'collections':[c.name for c in ob.users_collection],
         'bounds':[lo,hi],'polygons':len(ob.data.polygons) if ob.type=='MESH' else 0,
         'modifiers':[m.type for m in ob.modifiers],'materials':[m.name for m in ob.data.materials if m],
         'hidden':bool(ob.hide_render or ob.hide_get()),'parent':ob.parent.name if ob.parent else None}
    rows.append(row)
    for c in ob.users_collection:
        groups[c.name]['objects']+=1;groups[c.name]['polygons']+=row['polygons']
def camera_data(o):
    p=o.matrix_world.translation;direction=o.matrix_world.to_quaternion()@Vector((0,0,-1))
    return {'position':list(p),'direction':list(direction),'lens':o.data.lens}
camera=camera_data(bpy.data.objects['FP_Start'])
report={'source':'SkyTree_Master.blend','version':'V4 input for V5 production','blender_version':bpy.app.version_string,
        'objects':rows,'collections':dict(groups),'start_camera_blender_z_up':camera,
        'material_colors':{m.name:list(m.diffuse_color) for m in bpy.data.materials}}
(out/'source_geometry_inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
top=sorted(rows,key=lambda x:x['polygons'],reverse=True)[:25]
print(json.dumps({'collections':dict(groups),'largest_meshes':[{k:r[k] for k in ('name','polygons','bounds')} for r in top],
                  'start_camera':camera},ensure_ascii=False),flush=True)
