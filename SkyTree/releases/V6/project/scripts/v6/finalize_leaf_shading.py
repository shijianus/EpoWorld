"""Finish the V6 already-built thin-leaf corner normals before media output."""
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts/v6'))
from refine_foliage_v6 import apply_split_leaf_normals,apply_coverage_finish
from finish_glazing_and_fixture import apply as finish_glazing
from install_surface_filter import apply as install_surface_filter
surface_filter=install_surface_filter()
glazing=finish_glazing()
ireport=ROOT/'reports/v6/interior_v6.json';ii=json.loads(ireport.read_text());ii['glazing_and_practical']=glazing
ii['new_objects']=sorted(set(ii['new_objects']+glazing.get('added_living_window_curtain_objects',[])))
ii['added_objects_count']=len(ii['new_objects'])
ii['tier_objects']={str(t):sum(bpy.data.objects[n].get('v6_detail_tier')==t for n in ii['new_objects']) for t in range(4)}
ireport.write_text(json.dumps(ii,ensure_ascii=False,indent=2)+'\n')
coverage=apply_coverage_finish(bpy)
result=apply_split_leaf_normals(bpy)
report=ROOT/'reports/v6/foliage_v6.json';d=json.loads(report.read_text());d['thin_leaf_normal_finish']=result
if coverage.get('status')=='applied':d['coverage_finish']=coverage
report.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
native_path=ROOT/'native_scene_v6.json';native=json.loads(native_path.read_text());meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
native.update(objects=len(bpy.context.scene.objects),mesh_objects=len(meshes),mesh_instance_polygons=sum(len(o.data.polygons) for o in meshes),unique_mesh_polygons=sum(len(m.polygons) for m in {o.data for o in meshes}))
native['native_surface_filter']=surface_filter;native['environment_parameters']['surface_noise_filter']=1.
native_path.write_text(json.dumps(native,ensure_ascii=False,indent=2)+'\n')
for rel in ['native_scene_v6.json','reports/v6/foliage_v6.json','reports/v6/interior_v6.json']:
 p=ROOT/rel;txt=bpy.data.texts.get(p.name) or bpy.data.texts.new(p.name);txt.clear();txt.write(p.read_text())
bpy.context.scene.frame_set(1);bpy.context.scene.camera=bpy.data.objects['FP_Start']
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V6_THIN_LEAF_SHADING_SAVED',json.dumps(result),flush=True)
