"""Record V7 geometry facts from completed construction/export records.

python3 scripts/v7/write_geometry_records.py
No Blender launch, model import, scene edit or device benchmark is performed.
The GLB POSITION buffers describe exported geometry, not collision acceptance.
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('geometry_measurements', ROOT/'scripts/v6/write_proportions_v6.py')
measure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(measure)
measure.ROOT = ROOT

def read(name):
    return json.loads((ROOT/name).read_text())

def write(name, data):
    (ROOT/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')

canopy = read('reports/v7/canopy_v7.json')
interior = read('reports/v7/interior_v7.json')
native = read('native_scene_v7.json')
runtime = read('reports/v7/runtime_asset_report.json')
nav = read('runtime/navigation.json')
prior = read('proportions_v5.json')
patches = [p for p in canopy['patches'] if p.get('status') == 'created']
layers = {}
for layer in sorted({p['layer'] for p in patches}):
    rows = [p for p in patches if p['layer'] == layer]
    layers[layer] = {'patch_count':len(rows), 'leaf_count':sum(p['leaf_count'] for p in rows),
        **measure.native_dimensions(measure.bounds([p['actual_leaf_bounds_world_m'] for p in rows]))}
qualities = {q:measure.glb_geometry_record(ROOT/'exports'/('SkyTree_'+q.capitalize()+'.glb'))
             for q in ('mobile','standard','high','ultra')}
parameters = [
    ('基部主幹名義直徑',11.4,'original_design_parameter','scripts/build_scene.py levels[0]=(0,5.7); excludes root spread and bark relief'),
    ('入口淨寬',prior['main_entry_clear_width'],'inherited_V5_record','proportions_v5.json; retained doorway'),
    ('入口淨高',prior['main_entry_clear_height'],'inherited_V5_record','proportions_v5.json; retained doorway'),
    ('主要室內地板標高',.625,'V7_authored_surface','scripts/v7/rebuild_interior_v7.py; Blender Z-up'),
    ('主要室內名義半徑',3.62,'original_design_parameter','scripts/build_scene.py cut_interior radius'),
    ('外圍環路寬',4.3,'original_design_parameter','scripts/build_scene.py Road_Ring_Continuous'),
    ('接近小路寬',4.5,'original_design_parameter','scripts/build_scene.py Road_Approach'),
    ('院落環路寬',2.8,'original_design_parameter','scripts/build_scene.py Courtyard_Ring'),
    ('第一人稱眼高',nav['eye_height'],'current_navigation_setting','runtime/navigation.json'),
    ('簡化角色半徑',nav['radius'],'current_navigation_setting','runtime/navigation.json'),
    ('簡化角色身高',nav['body_height'],'current_navigation_setting','runtime/navigation.json'),
    ('可跨台階高度',nav['step_height'],'current_navigation_setting','runtime/navigation.json'),
]
proportions = {'version':'V7','units':'meters','evidence_level':'工程尺度；不是原作官方尺寸。',
    'axis_conventions':{'native':'Blender X/Y horizontal, Z vertical; entrance faces -Y',
                        'runtime':'glTF X/Z horizontal, Y vertical; (x,y,z) -> (x,z,-y)'},
    'native_leaf_count':canopy['total_main_tree_leaf_count'],
    'preserved_V5_leaf_count':canopy['preserved_original_leaf_count'],
    'added_foliage_layers':layers, 'runtime_geometry_by_quality':qualities,
    'engineering_parameters':[{'part':part,'value_m':value,'status':status,'source':source,
                               'relative_to_eye_height':round(value/nav['eye_height'],5)}
                              for part,value,status,source in parameters],
    'scope':'Bounds of actual completed export buffers plus declared engineering dimensions. No collision/FPS benchmark or official-scale claim.',
    'limits':['Native foliage layer bounds cover added patches only; complete tree and foliage bounds come from each exported GLB.',
              'Leaf and tree extents are geometric extremes, not a guarantee that every screen pixel hides branches.',
              'Different runtime leaf-retention profiles can have slightly different foliage bounds. Buildings and roads keep their layout.']}
write('proportions_v7.json',proportions)
spatial = {'version':'V7','basis':'Actual saved V5 scene, restored V5 leaves; reference interior TV007–TV009.',
    'canopy_report':'reports/v7/canopy_v7.json','interior_report':'reports/v7/interior_v7.json',
    'route_report':'reports/v7/camera_route_v7.json','navigation_report':'reports/v7/navigation_build.json',
    'preserved_original_leaves':canopy['preserved_original_leaf_count'],
    'added_leaves':canopy['added_leaf_count'],'added_patches':canopy['added_patch_count'],
    'canopy_changes':canopy.get('coverage_revision',{}),
    'architecture_exclusions':canopy['architecture_exclusions'],
    'reference_interior':{k:interior[k] for k in ('source_prop_map','floor','furniture_bounds_m','navigation_contract','quality_contract') if k in interior},
    'native_route_frames':[5001,7400], 'native_route_seconds':40,
    'scope':'Construction changes and actual asset records. Not a general zero-intersection or full-physics certification.'}
write('spatial_repairs_v7.json',spatial)
export = {'version':'V7','state':'Film_Base, frame 1', 'source':'SkyTree_Master.blend',
    'base_export':'exports/SkyTree_Base.glb','base_quality':'standard',
    'report':'reports/v7/runtime_asset_report.json',
    'qualities':{q:row['whole_model'] for q,row in runtime['qualities'].items()},
    'material_implementation':runtime.get('material_implementation'),
    'geometry_bounds':{q:row['whole_tree_geometry'] for q,row in qualities.items()},
    'native_only':['world and procedural environment','full weather and seasons','native lighting animation and compositor'],
    'web_extension':'Viewer adds a simplified all-main-tree-leaves gold transition; this is not a full native environment simulation.'}
write('export_stats_v7.json',export)
print(json.dumps({'version':'V7','leaves':native['leaf_count'],'added_layers':list(layers),
                  'ultra_tree_geometry':qualities['ultra']['whole_tree_geometry']},ensure_ascii=False))
