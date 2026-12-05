"""Read the current model for the requested V3 spatial repair.

This is targeted geometry diagnosis, not an environment preflight or a
general delivery acceptance test. It does not save or alter the Master.
"""
import bpy, json, math, sys, time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(bpy.data.filepath).resolve().parent
OUT=ROOT.parent/'structure_diagnosis';OUT.mkdir(exist_ok=True)
s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()

def info(o):
    e=o.evaluated_get(deps)
    corners=[e.matrix_world@Vector(v) for v in e.bound_box]
    return {'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,
            'location_world':list(o.matrix_world.translation),
            'bbox_min':[min(v[i] for v in corners) for i in range(3)],
            'bbox_max':[max(v[i] for v in corners) for i in range(3)],
            'mesh_polygons':len(e.data.polygons) if e.type=='MESH' else None,
            'materials':[m.name if m else None for m in getattr(o.data,'materials',[])],
            'visible':not(o.hide_render or o.hide_get())}

collections={}
for name in ['TREE_STRUCTURE','TREEHOUSE','TREE_FOLIAGE','TERRAIN_PATHS']:
    c=bpy.data.collections.get(name)
    selected=list(c.all_objects) if c else []
    if name=='TREE_FOLIAGE':selected=[o for o in selected if o.name.startswith(('FoliagePivot_','Crown_InnerVolume_'))]
    collections[name]=[info(o) for o in selected]

# Actual evaluated surface intersections for specific building/wood pairs.
def bvh_world(o):
    e=o.evaluated_get(deps);m=e.to_mesh()
    verts=[e.matrix_world@v.co for v in m.vertices]
    polys=[tuple(p.vertices) for p in m.polygons]
    tree=BVHTree.FromPolygons(verts,polys,all_triangles=False,epsilon=.002)
    e.to_mesh_clear();return tree

wood=[o for o in bpy.data.collections['TREE_STRUCTURE'].objects if o.name.startswith(('SkyTree_MainTrunk','Branch_Primary','Branch_Secondary','Root_Buttress'))]
houses=[o for o in bpy.data.collections['TREEHOUSE'].objects if o.name.startswith(('Bay_Wall_','Bay_Roof_','Bay_Balcony_','Entry_','Door_Blue'))]
wood_info={o.name:info(o) for o in wood};trees={}
def bounds_overlap(a,b):return all(a['bbox_min'][i]<=b['bbox_max'][i] and a['bbox_max'][i]>=b['bbox_min'][i] for i in range(3))
hits=[]
for house in houses:
    hi=info(house);ht=None
    for branch in wood:
        if not bounds_overlap(hi,wood_info[branch.name]):continue
        if ht is None:ht=bvh_world(house)
        if branch.name not in trees:trees[branch.name]=bvh_world(branch)
        pairs=ht.overlap(trees[branch.name])
        if pairs:hits.append({'building':house.name,'wood':branch.name,'surface_triangle_pairs':len(pairs)})

result={'source':str(ROOT/'SkyTree_Master.blend'),'collections':collections,
        'building_wood_surface_intersections':hits,
        'note':'Surface contacts are evidence for manual geometric classification. Intended fasteners and load-bearing contacts are not automatically defects.'}
(OUT/'structure_inventory.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'inventory':str(OUT/'structure_inventory.json'),'specific_building_wood_surface_intersections':hits},ensure_ascii=False),flush=True)

if '--render' in sys.argv:
    s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.film_transparent=False
    display=s.display.shading;display.light='STUDIO';display.color_type='SINGLE';display.single_color=(.62,.65,.63)
    display.show_shadows=True;display.show_cavity=True;display.cavity_type='BOTH';display.show_specular_highlight=False
    display.background_type='WORLD';s.world.color=(.16,.19,.20)
    s.display.render_aa='8'
    for name in ['ENV_SKY_WEATHER','SPECIAL_LIGHTS','REF']:
        c=bpy.data.collections.get(name)
        if c:c.hide_render=True
    for label,pos,target,lens in [
        ('01_Front_Structure',(31,-52,22),(0,0,15),40),
        ('02_Rear_Structure',(-35,49,22),(0,0,15),40),
        ('03_Bay_Junctions',(17,-25,12),(0,0,9),55),
        ('04_Entry_Contact',(7,-12,3.2),(0,-4.6,2.4),43),
    ]:
        camera=bpy.data.cameras.new('Diagnosis_'+label);o=bpy.data.objects.new(camera.name,camera);s.collection.objects.link(o)
        o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();camera.lens=lens
        s.camera=o;s.render.filepath=str(OUT/(label+'.png'))
        start=time.monotonic();bpy.ops.render.render(write_still=True)
        print(json.dumps({'diagnostic_render':label,'seconds':round(time.monotonic()-start,2)}),flush=True)
        bpy.data.objects.remove(o,do_unlink=True)
