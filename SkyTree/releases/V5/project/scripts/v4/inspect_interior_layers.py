"""Read actual V3 interior functional layers for the focused V4 reconstruction.
No Master save and no exterior mesh changes.
"""
import bpy, json, importlib.util, math
from pathlib import Path
from mathutils import Vector
root=Path(bpy.data.filepath).resolve().parent
spec=importlib.util.spec_from_file_location('v3_interior_measure',root/'scripts/v3/repair_interior_layout.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
scene=bpy.context.scene;scene.frame_set(1)
interior=bpy.data.collections['INTERIOR']
objects=list(interior.all_objects)
outside=[ob for ob in scene.objects if ob.name.startswith(('V3_Window_','V3_Entry_'))]
surfaces=m._surfaces(bpy,objects+outside)
rows=[]
for ob in objects:
    surface=surfaces.get(ob.name)
    r={'name':ob.name,'type':ob.type,'parent':ob.parent.name if ob.parent else None,
       'location':list(ob.location),'rotation':list(ob.rotation_euler),'dimensions':list(ob.dimensions),
       'materials':[slot.material.name if slot.material else None for slot in ob.material_slots],
       'drivers':[(f.data_path,f.array_index,f.driver.expression) for f in ob.animation_data.drivers] if ob.animation_data else []}
    if surface:r.update(m._summary(surface))
    rows.append(r)
pairs=[]
arch=[n for n in surfaces if n.startswith(('Interior_Wall_','Ceiling_Rafter_','V2_Interior_Window_','V2_Interior_Wall_Trim_','V3_Window_','Pendant_')) or n=='Interior_Ceiling']
for i,a in enumerate(arch):
    for b in arch[i+1:]:
        sa,sb=surfaces[a],surfaces[b]
        if m._overlap_bounds(sa['bbox'],sb['bbox']):
            overlap=sa['bvh'].overlap(sb['bvh'])
            if overlap:pairs.append({'a':a,'b':b,'crossing_triangle_pairs':len(overlap)})
rafters=[surfaces[n] for n in surfaces if n.startswith('Ceiling_Rafter_')]
floor=[surfaces[n] for n in surfaces if n.startswith('Floor_Plank_')]
report={'source':bpy.data.filepath,'scope':'All INTERIOR functional layers plus read-only existing entry/window interface meshes.',
        'objects':rows,'architectural_surface_pairs':pairs,
        'ceiling_underside_z':surfaces['Interior_Ceiling']['bbox'][0][2],
        'rafter_highest_z':max(s['bbox'][1][2] for s in rafters),
        'rafter_max_radius':max(s['radius'] for s in rafters),
        'stave_highest_z':max(s['bbox'][1][2] for n,s in surfaces.items() if n.startswith('Interior_Wall_Stave_')),
        'plank_top_z':max(s['bbox'][1][2] for s in floor),
        'entry_interfaces':{n:m._summary(s) for n,s in surfaces.items() if n.startswith('V3_Entry_')},
        'notes':['Surface pairs are observations, not a global error count: intentional joinery is retained separately in the V4 repair report.']}
out=root/'reports/v4';out.mkdir(exist_ok=True,parents=True)
(out/'interior_layers_before.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('V4_INTERIOR_LAYER_OBSERVATIONS '+json.dumps({k:report[k] for k in ['ceiling_underside_z','rafter_highest_z','rafter_max_radius','stave_highest_z','plank_top_z']},ensure_ascii=False),flush=True)
for r in rows:
    if r['name'].startswith(('Pendant_','Teapot_Spout','V2_Interior_Window_','Interior_Ceiling','V2_Interior_Wall_Trim_')):
        print('LAYER '+json.dumps(r,ensure_ascii=False),flush=True)
print('ARCHITECTURAL_PAIRS '+json.dumps(pairs,ensure_ascii=False),flush=True)
