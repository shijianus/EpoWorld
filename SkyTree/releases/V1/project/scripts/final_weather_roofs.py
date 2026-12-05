"""Author fixed shelter exclusions for the three existing farmhouses.

  blender -b SkyTree_Master.blend -P scripts/final_weather_roofs.py

Each generated rain/snow element is eight local vertices and two quads. Filter
elements using their unrotated base XY positions. Material slots and remaining
geometry are preserved. Vertical fall phases are retained; tilt and lateral
drivers are aligned with the cloud wind direction. The central
17m shelter was already generated; three additional 15m-radius zones include
conservative lateral wind clearance. This is static authored shelter geometry,
not a general roof collision system. No rendering or validation is performed.
"""
import bpy
import json
from pathlib import Path
import sys

ROOT=Path(bpy.data.filepath).resolve().parent
SCRIPT_DIR=Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0,str(SCRIPT_DIR))
from environment_system import ROOF_EXCLUSION_ZONES, _driver

SHELTER_NOTE='降水采用固定基准XY排除区：主树屋(0,0)半径17m；三个农舍(-48,-12)、(42,-48)、(36,36)各半径15m，包含保守的风漂移余量。这是按现有屋顶布置制作的排除范围，不是通用屋顶碰撞；新增或移动建筑需同步修改排除区。'
WIND_NOTE='云与雨雪均沿+cos/+sin的风向移动；雨丝上端向上风倾斜，降水横向漂移复用既有竖向下落fmod相位。这是统一方向的展示近似，不是流体模拟。'

def align_precipitation_wind(obj,control):
    # Read the already-authored vertical cycle itself: no phase is regenerated,
    # no extra random value is consumed, and repeated runs are idempotent.
    curve=obj.animation_data.drivers.find('location',index=2)
    falling_cycle='(-('+curve.driver.expression+'))'
    variables={'w':'wind_strength','d':'wind_direction'}
    _driver(obj,'rotation_euler','.055*w*sin(d*.01745329252)',control,variables,0)
    _driver(obj,'rotation_euler','-.055*w*cos(d*.01745329252)',control,variables,1)
    _driver(obj,'location','.03*w*'+falling_cycle+'*cos(d*.01745329252)',control,variables,0)
    _driver(obj,'location','.03*w*'+falling_cycle+'*sin(d*.01745329252)',control,variables,1)

def blocked(x,y):
    return any((x-zone['center_xy_m'][0])**2+(y-zone['center_xy_m'][1])**2 < zone['radius_m']**2 for zone in ROOF_EXCLUSION_ZONES[1:])

def shelter_mesh(obj):
    old=obj.data
    rejected=set()
    removed=0
    for begin in range(0,len(old.vertices),8):
        indices=list(range(begin,min(begin+8,len(old.vertices))))
        x=sum(old.vertices[i].co.x for i in indices)/len(indices)
        y=sum(old.vertices[i].co.y for i in indices)/len(indices)
        if blocked(x,y):
            rejected.update(indices)
            removed+=1
    if not rejected:
        return {'object':obj.name,'removed_elements':0,'retained_elements':len(old.vertices)//8}
    mapping={}
    vertices=[]
    for vertex in old.vertices:
        if vertex.index not in rejected:
            mapping[vertex.index]=len(vertices)
            vertices.append(tuple(vertex.co))
    faces=[]; face_style=[]
    for polygon in old.polygons:
        if all(index in mapping for index in polygon.vertices):
            faces.append(tuple(mapping[index] for index in polygon.vertices))
            face_style.append((polygon.material_index,polygon.use_smooth))
    mesh=bpy.data.meshes.new(old.name+'_RoofSheltered')
    mesh.from_pydata(vertices,[],faces)
    for material in old.materials:
        mesh.materials.append(material)
    for polygon,style in zip(mesh.polygons,face_style):
        polygon.material_index=style[0]
        polygon.use_smooth=style[1]
    mesh.update()
    obj.data=mesh
    obj['fixed_roof_exclusion_note']=SHELTER_NOTE
    if old.users==0:
        bpy.data.meshes.remove(old)
    return {'object':obj.name,'removed_elements':removed,'retained_elements':len(vertices)//8,'retained_vertices':len(vertices),'retained_faces':len(faces)}

def refresh_descriptions(scene,records):
    scene['weather_roof_handling']=SHELTER_NOTE
    scene['weather_wind_handling']=WIND_NOTE
    scene['weather_roof_exclusion_revision']='existing_main_treehouse_and_three_farmhouses_aligned_wind_v2'
    control=bpy.data.objects.get('ENV_Control')
    if control:
        control['precipitation_shelter_note']=SHELTER_NOTE
        control.id_properties_ui('rain_amount').update(description='室外降雨可见度；主树屋和三个农舍的固定屋顶排除区不生成降水。')
        control.id_properties_ui('snowfall_amount').update(description='室外降雪量，与积雪厚度独立；主树屋和三个农舍采用固定排除区。')
    env_path=SCRIPT_DIR/'environment_controls.json'
    if env_path.exists():
        env=json.loads(env_path.read_text(encoding='utf-8'))
        env['precipitation_shelter_exclusion_zones']=ROOF_EXCLUSION_ZONES
        env['precipitation_shelter_method']=SHELTER_NOTE
        env['precipitation_wind_method']=WIND_NOTE
        if 'parameters' in env:
            env['parameters']['rain_amount']['description']='室外降雨可见度；主树屋和三个农舍采用固定屋顶排除区。'
            env['parameters']['snowfall_amount']['description']='室外雪花可见度；独立于积雪厚度，采用四处固定屋顶排除区。'
        env_path.write_text(json.dumps(env,ensure_ascii=False,indent=2),encoding='utf-8')
        embedded=bpy.data.texts.get('environment_controls.json') or bpy.data.texts.new('environment_controls.json')
        embedded.clear(); embedded.write(env_path.read_text(encoding='utf-8'))
    report={'revision':'fixed_existing_roofs_and_aligned_wind_v2','zones':ROOF_EXCLUSION_ZONES,'method':SHELTER_NOTE,'wind_method':WIND_NOTE,'wind_driven_objects':len(records),'total_removed_elements_in_this_run':sum(record['removed_elements'] for record in records),'objects':records,'note':'直接从现有降水网格制作固定遮雨区域；保留材质和竖向相位，将横向/倾斜驱动统一为顺风。未执行渲染或碰撞测试。'}
    (ROOT/'weather_roof_exclusions.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for filename in ['README.md','reference_manifest.json','weather_roof_exclusions.json']:
        path=ROOT/filename
        if path.exists():
            text=bpy.data.texts.get(filename) or bpy.data.texts.new(filename)
            text.clear(); text.write(path.read_text(encoding='utf-8'))
    mesh_objects=[obj for obj in scene.objects if obj.type=='MESH']
    unique={obj.data.as_pointer():obj.data for obj in mesh_objects}
    stats_path=ROOT/'final_scene_stats.json'
    stats=json.loads(stats_path.read_text(encoding='utf-8')) if stats_path.exists() else {}
    stats.update({'stage':'final native scene after fixed roof precipitation exclusions','blender_version':bpy.app.version_string,'objects':len(scene.objects),'mesh_objects':len(mesh_objects),'unique_scene_meshes':len(unique),'unique_scene_mesh_polygons':sum(len(mesh.polygons) for mesh in unique.values()),'instance_mesh_polygons':sum(len(obj.data.polygons) for obj in mesh_objects),'weather_roof_exclusions':ROOF_EXCLUSION_ZONES,'note':'直接记录正在保存的最终数据；未重新打开、导入或执行验收。'})
    stats_path.write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    return report

def main():
    scene=bpy.context.scene
    control=bpy.data.objects['ENV_Control']
    records=[]
    for obj in list(scene.objects):
        if obj.type=='MESH' and obj.name.startswith(('ENV_Rain_','ENV_Snowfall_')):
            align_precipitation_wind(obj,control)
            records.append(shelter_mesh(obj))
    report=refresh_descriptions(scene,records)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
    print('FIXED_ROOF_PRECIPITATION_SAVED '+json.dumps(report,ensure_ascii=False),flush=True)

if __name__=='__main__':
    main()
