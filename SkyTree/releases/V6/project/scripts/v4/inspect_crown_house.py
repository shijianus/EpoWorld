import bpy,json,os
from mathutils import Vector
out=[]
for o in bpy.data.collections['TREEHOUSE'].all_objects:
    if o.name.startswith(('Treehouse_Bay','Bay_','V3_Bay','Entrance_','Awning_')):
        out.append({'name':o.name,'type':o.type,'loc':list(o.location),'rot':list(o.rotation_euler),'dim':list(o.dimensions),'parent':o.parent.name if o.parent else None,'bounds':[[round(v,3) for v in (o.matrix_world@Vector(c))] for c in o.bound_box] if o.type!='EMPTY' else [],'mods':[m.type for m in o.modifiers]})
p=os.path.dirname(bpy.data.filepath)+'/reports/v4'
os.makedirs(p,exist_ok=True)
json.dump({'house':out,'foliage_guides':[{'name':o.name,'loc':list(o.location),'rot':list(o.rotation_euler),'drivers':[d.driver.expression for d in o.animation_data.drivers] if o.animation_data else []} for o in bpy.data.collections['TREE_FOLIAGE'].objects if o.type=='EMPTY'],'materials':list(bpy.data.materials.keys())},open(p+'/crown_house_before.json','w'),indent=2)
print('V4_OBJECT_LAYOUT_WRITTEN',len(out),flush=True)
