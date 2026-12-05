"""Record V6 engineering proportions from existing production data only.

Run with system Python, not Blender. This reads the saved coverage report,
already-produced GLB POSITION buffers, inherited dimensions and navigation
settings. It does not open Blender, change geometry, import/export models or
perform acceptance/collision/performance tests. Dimensions are project
engineering choices, never official film measurements.
"""
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def bounds(rows):
    if not rows:
        return None
    return [[float(min(row[0][axis] for row in rows)) for axis in range(3)],
            [float(max(row[1][axis] for row in rows)) for axis in range(3)]]


def native_dimensions(box):
    low, high = box
    return {'bounds_blender_xyz_m': box,
            'width_x_m': round(high[0]-low[0], 5),
            'depth_y_m': round(high[1]-low[1], 5),
            'vertical_extent_z_m': round(high[2]-low[2], 5),
            'lowest_elevation_z_m': round(low[2], 5),
            'highest_elevation_z_m': round(high[2], 5)}


def gltf_dimensions(box):
    low, high = box
    return {'bounds_gltf_xyz_m': box,
            'width_x_m': round(high[0]-low[0], 5),
            'depth_z_m': round(high[2]-low[2], 5),
            'vertical_extent_y_m': round(high[1]-low[1], 5),
            'lowest_elevation_y_m': round(low[1], 5),
            'highest_elevation_y_m': round(high[1], 5)}


def quaternion_matrix(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]],dtype=np.float64)


def glb_geometry_record(path):
    raw=path.read_bytes();offset=12;doc=None;binary=None
    while offset<len(raw):
        length,kind=struct.unpack_from('<I4s',raw,offset);offset+=8
        payload=memoryview(raw)[offset:offset+length];offset+=length
        if kind==b'JSON':doc=json.loads(bytes(payload))
        elif kind==b'BIN\0':binary=payload
    measurements=[]
    for node in doc['nodes']:
        extra=node.get('extras',{});kind=extra.get('kind')
        if extra.get('zone')!='core' or kind not in ('trunk','branch','foliage'):
            continue
        transform=np.eye(4)
        if 'matrix' in node:
            transform=np.array(node['matrix'],dtype=float).reshape(4,4).T
        else:
            transform[:3,:3]=quaternion_matrix(node.get('rotation',(0,0,0,1)))@np.diag(node.get('scale',(1,1,1)))
            transform[:3,3]=node.get('translation',(0,0,0))
        primitive_bounds=[];position_counts=0
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            accessor=doc['accessors'][primitive['attributes']['POSITION']]
            view=doc['bufferViews'][accessor['bufferView']]
            # The production writer emits FLOAT VEC3 positions with baked world
            # coordinates. Preserve legal byteStride if a future writer uses it.
            if accessor['componentType']!=5126 or accessor['type']!='VEC3':
                raise ValueError('Unsupported POSITION representation in '+str(path))
            stride=view.get('byteStride',12)
            start=view.get('byteOffset',0)+accessor.get('byteOffset',0)
            points=np.ndarray((accessor['count'],3),dtype='<f4',buffer=binary,offset=start,strides=(stride,4))
            world=points@transform[:3,:3].T+transform[:3,3]
            primitive_bounds.append([world.min(axis=0).tolist(),world.max(axis=0).tolist()])
            position_counts+=len(points)
        measurements.append({'node':node['name'],'kind':kind,'bounds':bounds(primitive_bounds),'position_count':position_counts})
    foliage=[row for row in measurements if row['kind']=='foliage']
    return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'source':'POSITION float buffers of the already-produced GLB, aggregated by core trunk / branch / foliage node kind.',
            'up_axis':'Y','coordinate_mapping':'Blender (x,y,z) -> glTF (x,z,-y)',
            'whole_tree_geometry':gltf_dimensions(bounds([row['bounds'] for row in measurements])),
            'foliage_only':gltf_dimensions(bounds([row['bounds'] for row in foliage])),
            'tree_mesh_nodes':len(measurements),'foliage_mesh_nodes':len(foliage),
            'scope':'Geometry extents only. This is not a collision shape, canopy opacity measurement or device performance test.'}


def main():
    foliage=json.loads((ROOT/'reports/v6/foliage_v6.json').read_text())
    old=json.loads((ROOT/'proportions_v5.json').read_text())
    initial=json.loads((ROOT/'proportions.json').read_text())
    nav=json.loads((ROOT/'runtime/navigation.json').read_text())
    rows=foliage['coverage_finish']['objects']
    native=native_dimensions(bounds([row['final_world_bounds_m'] for row in rows]))
    layers={role:native_dimensions(bounds([row['final_world_bounds_m'] for row in rows if row['patch_role']==role]))
            for role in ('outer','middle','top','collar')}
    qualities={q:glb_geometry_record(ROOT/'exports'/('SkyTree_'+q.capitalize()+'.glb')) for q in ('mobile','standard','high','ultra')}
    scale_rows=[
        {'part':'基部主幹名義直徑','value_m':11.4,'measurement_status':'inherited_design_parameter_not_remeasured_in_V6',
         'source':'scripts/build_scene.py levels[0]=(0,5.7); original nominal diameter is 2 ×5.7m before fluting, root unions and later edits.',
         'note':'樹皮起伏與外擴根部會超出此名義直徑；不得稱為 V6 實測最外徑。'},
        {'part':'入口淨寬','value_m':old['main_entry_clear_width'],'measurement_status':'V5_record_inherited_geometry_not_remeasured_in_V6','source':'proportions_v5.json'},
        {'part':'入口淨高','value_m':old['main_entry_clear_height'],'measurement_status':'V5_record_inherited_geometry_not_remeasured_in_V6','source':'proportions_v5.json'},
        {'part':'主要室內地面標高','value_m':old['interior_floor_top_native_z'],'measurement_status':'V5_record_inherited_geometry_not_remeasured_in_V6','source':'proportions_v5.json; Blender Z-up'},
        {'part':'主要室內名義半徑','value_m':3.62,'measurement_status':'inherited_design_parameter_not_remeasured_in_V6','source':'scripts/build_scene.py cut_interior radius=3.62'},
        {'part':'外圍環路寬度','value_m':4.3,'measurement_status':'inherited_design_parameter_not_remeasured_in_V6','source':"scripts/build_scene.py ribbon('Road_Ring_Continuous',ring,4.3,...)"},
        {'part':'接近小路寬度','value_m':4.5,'measurement_status':'inherited_design_parameter_not_remeasured_in_V6','source':"scripts/build_scene.py ribbon('Road_Approach',...,4.5,...)"},
        {'part':'院落內環路寬度','value_m':2.8,'measurement_status':'inherited_design_parameter_not_remeasured_in_V6','source':"scripts/build_scene.py ribbon('Courtyard_Ring',...,2.8,...)"},
        {'part':'第一人稱眼高','value_m':nav['eye_height'],'measurement_status':'current_runtime_navigation_setting','source':'runtime/navigation.json eye_height'},
        {'part':'角色簡化碰撞半徑','value_m':nav['radius'],'measurement_status':'current_runtime_navigation_setting','source':'runtime/navigation.json radius'},
        {'part':'角色簡化身高','value_m':nav['body_height'],'measurement_status':'current_runtime_navigation_setting','source':'runtime/navigation.json body_height'},
        {'part':'可跨階高設定','value_m':nav['step_height'],'measurement_status':'current_runtime_navigation_setting','source':'runtime/navigation.json step_height'},
    ]
    for row in scale_rows:
        row['relative_to_eye_height']=round(row['value_m']/nav['eye_height'],5)
        row['relative_to_inherited_entry_height']=round(row['value_m']/old['main_entry_clear_height'],5)
    data={'version':'V6','units':'meters','evidence_level':'工程尺度與使用者授權的原創場景設計；不是原作官方尺寸。',
          'production_method':'從既有構建報告、已輸出的 GLB POSITION 資料及原始腳本計算。未啟動 Blender、未重開工程、未重導出或修改模型。',
          'axis_conventions':{'native_blender':'X/Y horizontal, Z vertical; main entrance toward -Y','runtime_gltf':'X/Z horizontal, Y vertical; Blender (x,y,z) -> (x,z,-y)'},
          'native_foliage_report':{'source':'reports/v6/foliage_v6.json coverage_finish.objects[].final_world_bounds_m',
               'frame_context':'Coverage report records transformed Basis leaf vertices with native frame1 pivot transforms; evaluated GLB also includes active leaf shape keys, so tiny differences are expected.',
               'leaf_count':foliage['new_leaf_count'],'patch_count':foliage['patch_count'],**native,'layers':layers},
          'runtime_geometry_by_quality':qualities,
          'current_engineering_parameters':scale_rows,
          'road_centerline_design':{'outer_ellipse_semiaxes_m':[33*1.06,33*.94],'courtyard_circle_radius_m':11.1,
               'measurement_status':'inherited_design_parameters_not_remeasured_in_V6','source':'scripts/build_scene.py ring and Courtyard_Ring construction'},
          'navigation_settings':{k:nav[k] for k in ('eye_height','body_height','radius','step_height','walk_speed','run_multiplier','max_slope_degrees')},
          'dimension_terms':{'冠幅':'水平寬度 X 及水平縱深 Y（Blender）或 Z（glTF），兩者分別列出，不把高度當作冠幅。',
               '樹冠垂直厚度':'最上層葉頂減最下層葉底，與從地面至樹頂的高度不同。',
               '樹頂標高':'相對工程座標原點的最高葉頂，不等於每一地點地面至葉頂的高度。',
               '整樹幾何高度':'包含樹幹、枝條和葉片的最高與最低座標差；根部可能延伸到地面原點以下。'},
          'historical_v5_do_not_use_as_v6':{'source':'proportions_v5.json','record':old,
               'note':'V5 的33.790m寬、34.778m高、34.710m深僅是上一版完整樹幾何資料；保留供追溯，不代替本次 V6 值。'},
          'historical_initial_nominal_design':{'source':'proportions.json','record':initial,
               'note':'原始34.2m名義樹高、39m名義冠幅等是早期工程目標，不能寫成 V6 實際輸出測量值。'},
          'limitations':['道路、門洞、主幹截面和地板尺寸沒有在本次重新量測；已明確標註繼承記錄或原始設計參數。',
                        '葉片邊界是幾何極值，不代表輪廓內每個像素都被葉片遮住，也不構成全場景碰撞或可行走保證。',
                        '不同 LOD 為維持覆蓋會放大保留葉片，所以四檔的冠幅極值可略有不同；主幹、房屋和道路沒有因此移位。']}
    path=ROOT/'proportions_v6.json';path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'path':str(path),'native_foliage':native,'collar':layers['collar'],
                      'ultra_tree':qualities['ultra']['whole_tree_geometry'],'ultra_foliage':qualities['ultra']['foliage_only']},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
