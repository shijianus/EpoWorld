"""Final integration and GLB delivery production for Blender 4.3.2.

Run after build_scene.py has saved the master:
  blender -b SkyTree_Master.blend -P scripts/finalize_export.py

Retimes the authored route once to 2001–2720 (720 frames / 24 fps), adds
adjustable eye-height offset, connects surrounding vegetation to seasons, then
saves the complete native master. Only afterward, an in-memory export scene is
created with evaluated geometry and simple compatible PBR materials. That
export scene never overwrites the master. This is not a validation, reopening
test or GLB reimport; no such checks are performed by this script.

The scene's integration marker prevents double retiming if an interrupted GLB
export must be resumed. build_scene.py remains the original construction step.
"""
import bpy
import json
from pathlib import Path
try:
    import resource
except ImportError:
    resource=None
import sys
import time
from mathutils import Matrix

ROOT=Path(bpy.data.filepath).resolve().parent
SCRIPT_DIR=Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0,str(SCRIPT_DIR))
from environment_system import _season_tint, _driver

CORE_COLLECTIONS=('TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS')
OLD_WALK=(2001,2480)
NEW_WALK=(2001,2720)
OLD_RAIN=(2601,2841)
NEW_RAIN=(3001,3241)
INTEGRATION_MARKER='SkyTree_Finalized_30s_Integration_v1'

def remap_walk(frame):
    return NEW_WALK[0]+(frame-OLD_WALK[0])*(NEW_WALK[1]-NEW_WALK[0])/(OLD_WALK[1]-OLD_WALK[0])

def retime_object(obj,include_rain=False):
    if not obj or not obj.animation_data or not obj.animation_data.action:
        return 0
    changed=0
    for fc in obj.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            frame=float(key.co.x)
            if OLD_WALK[0]-.001<=frame<=OLD_WALK[1]+.001:
                transform=remap_walk
            elif include_rain and OLD_RAIN[0]-.001<=frame<=OLD_RAIN[1]+.001:
                transform=lambda f:f+400
            else:
                continue
            left=key.handle_left.x; right=key.handle_right.x
            key.co.x=transform(frame)
            key.handle_left.x=transform(left)
            key.handle_right.x=transform(right)
            changed+=1
        fc.update()
    return changed

def update_timeline_files(scene):
    timeline={
        'fps':24,
        'first_person_walk':{'camera':'FP_Start','frames':[2001,2720],'duration_seconds':30.0,'eye_height_default_m':1.6,'eye_offset_object':'FP_Rig','eye_offset_property':'eye_height_offset'},
        'day_night':[1001,1241],
        'seasons':[1301,1541],
        'special_lights':[1601,1841],
        'rain_to_after':[3001,3241],
        'scene_end':3241,
        'retiming_note':'原2001–2480路线按时间比例映射到2001–2720；空间路线和机位顺序保持原设计。',
    }
    preset_path=ROOT/'presets.json'
    if preset_path.exists():
        content=json.loads(preset_path.read_text(encoding='utf-8'))
        preset_list=content.get('presets',[]) if isinstance(content,dict) else content
        package={'presets':preset_list,'timeline':timeline}
        preset_path.write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding='utf-8')
        embedded=bpy.data.texts.get('presets.json') or bpy.data.texts.new('presets.json')
        embedded.clear(); embedded.write(preset_path.read_text(encoding='utf-8'))
    environment_path=SCRIPT_DIR/'environment_controls.json'
    if environment_path.exists():
        environment=json.loads(environment_path.read_text(encoding='utf-8'))
        environment.setdefault('demos',{})['first_person_walk']=[2001,2720]
        environment['demos']['rain_to_after']=[3001,3241]
        environment['camera_rig']=timeline['first_person_walk']
        environment['additional_seasonal_materials']='Grass_Blade, Grass_Tip, Field_*'
        environment['stable_partial_leaf_density']='sorted LeafCluster_* objects, every ninth object; autumn scale ×0.82, winter ×0.88, with continuous interpolation'
        environment_path.write_text(json.dumps(environment,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'timeline_manifest.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=2),encoding='utf-8')
    start=bpy.data.texts.get('START_HERE_中文.txt')
    if start:
        text=start.as_string().replace('2001–2480','2001–2720（约30秒）')
        if 'FP_Rig' not in text:
            text+='\n眼高调整：FP_Rig > 自定义属性 eye_height_offset；默认0，基础眼高1.6m。\n视角调整：FP_Start 的相机数据属性 > 焦距。\n降雨至雨后演示：3001–3241。\n'
        start.clear(); start.write(text)
    return timeline

def integrate(scene):
    fp=bpy.data.objects['FP_Start']
    env=bpy.data.objects['ENV_Control']
    result={'retimed':False,'retimed_keyframe_points':0,'extra_seasonal_materials':[],'density_controlled_leaf_clusters':0}
    if not scene.get(INTEGRATION_MARKER,False):
        result['retimed_keyframe_points']=retime_object(fp)+retime_object(env,True)
        for marker in scene.timeline_markers:
            old=marker.frame
            if OLD_WALK[0]<=old<=OLD_WALK[1]:
                marker.frame=int(round(remap_walk(old)))
            elif OLD_RAIN[0]<=old<=OLD_RAIN[1]:
                marker.frame=old+400
        scene.frame_set(1)
        controls=bpy.data.collections.get('CONTROLS')
        if controls is None:
            controls=bpy.data.collections.new('CONTROLS'); scene.collection.children.link(controls)
        rig=bpy.data.objects.get('FP_Rig')
        if rig is None:
            rig=bpy.data.objects.new('FP_Rig',None); controls.objects.link(rig)
        rig.empty_display_type='PLAIN_AXES'; rig.empty_display_size=.75
        rig.location=(0,0,0)
        rig['eye_height_offset']=0.0
        rig.id_properties_ui('eye_height_offset').update(min=-.6,max=1.2,soft_min=-.4,soft_max=.6,description='米；在已制作漫游眼高上增加垂直偏移。默认0对应约1.6米基础眼高。')
        rig['base_eye_height_m']=1.6
        rig['usage']='调整eye_height_offset改变预设漫游眼高；FP_Start相机数据中的lens直接调整视角。大幅修改眼高后不代表有碰撞控制。'
        fp.parent=rig; fp.matrix_parent_inverse=Matrix.Identity(4)
        _driver(rig,'location','h',rig,{'h':'eye_height_offset'},2)
        fp['walk_frame_start']=2001; fp['walk_frame_end']=2720
        fp['fov_adjustment']='Camera Data > Lens. The lens remains directly editable and has no driver.'
        for material in bpy.data.materials:
            if material.name in ('Grass_Blade','Grass_Tip') or material.name.startswith('Field_'):
                if material.use_nodes and 'ENV_Season_Tint' not in material.node_tree.nodes:
                    _season_tint(material,env,'grass')
                    result['extra_seasonal_materials'].append(material.name)
        candidates=sorted((o for o in scene.objects if o.name.startswith('LeafCluster_') and 'Shrub' not in o.name),key=lambda o:o.name)
        density='(1-.18*max(0,1-abs(4*s-2))-.12*max(0,1-abs(4*s-3)))'
        for index,obj in enumerate(candidates):
            if index%9:
                continue
            for axis,value in enumerate(tuple(obj.scale)):
                _driver(obj,'scale','%.8f*'%value+density,env,{'s':'season_phase'},axis)
            obj['seasonal_density_note']='稳定编号每9个选1；秋冬略减叶体积，无重新随机生成。'
            result['density_controlled_leaf_clusters']+=1
        scene[INTEGRATION_MARKER]=True
        scene['finalized_walk_seconds']=30.0
        scene['finalized_rain_range']='3001–3241'
        result['retimed']=True
    else:
        print('INTEGRATION_ALREADY_APPLIED: route retiming is not repeated.',flush=True)
    scene.frame_start=1; scene.frame_end=3241; scene.render.fps=24
    scene.camera=fp; scene.frame_set(1)
    result['timeline']=update_timeline_files(scene)
    return result

def simple_material(original,cache):
    key=original.as_pointer() if original else 0
    if key in cache:
        return cache[key]
    name=(original.name if original else 'Unassigned')+'_GLB_PBR'
    material=bpy.data.materials.new(name); material.use_nodes=True
    diffuse=tuple(original.diffuse_color) if original else (.55,.55,.55,1)
    material.diffuse_color=diffuse
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=diffuse
    shader.inputs['Roughness'].default_value=.7
    if original and original.use_nodes:
        old=next((n for n in original.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if old:
            shader.inputs['Roughness'].default_value=old.inputs['Roughness'].default_value
            shader.inputs['Metallic'].default_value=old.inputs['Metallic'].default_value
    shader.inputs['Alpha'].default_value=diffuse[3]
    cache[key]=material
    return material

def make_export_scene(source_scene):
    source_scene.frame_set(1)
    bpy.context.view_layer.update()
    depsgraph=bpy.context.evaluated_depsgraph_get()
    sources={}
    for name in CORE_COLLECTIONS:
        collection=bpy.data.collections.get(name)
        if collection:
            for obj in collection.all_objects:
                if obj.type not in ('MESH','CURVE'):
                    continue
                if obj.name.startswith(('Snow_','Autumn_')):
                    continue
                if obj.hide_render or obj.hide_viewport or obj.hide_get():
                    continue
                sources[obj.as_pointer()]=obj
    exported_scene=bpy.data.scenes.new('SkyTree_GLB_Export_Copy')
    exported_scene.unit_settings.system='METRIC'; exported_scene.unit_settings.scale_length=1.0
    mesh_cache={}; mat_cache={}; objects=[]; curves=0
    for source in sorted(sources.values(),key=lambda o:o.name):
        evaluated=source.evaluated_get(depsgraph)
        plain=source.type=='MESH' and not source.modifiers
        key=('shared',source.data.as_pointer()) if plain else ('evaluated',source.as_pointer())
        mesh=mesh_cache.get(key)
        if mesh is None:
            mesh=source.data.copy() if plain else bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=depsgraph)
            mesh.name=source.data.name+'_GLB'
            if not mesh.materials:
                mesh.materials.append(simple_material(None,mat_cache))
            else:
                for slot,material in enumerate(list(mesh.materials)):
                    mesh.materials[slot]=simple_material(material,mat_cache)
            mesh_cache[key]=mesh
        obj=bpy.data.objects.new(source.name,mesh)
        obj.matrix_world=evaluated.matrix_world.copy()
        exported_scene.collection.objects.link(obj)
        objects.append(obj)
        if source.type=='CURVE': curves+=1
    return exported_scene,objects,{'source_core_collections':list(CORE_COLLECTIONS),'exported_objects':len(objects),'converted_curve_objects':curves,'unique_export_meshes':len(mesh_cache),'unique_export_materials':len(mat_cache),'unique_export_mesh_polygons':sum(len(m.polygons) for m in mesh_cache.values()),'object_instance_mesh_polygons':sum(len(o.data.polygons) for o in objects),'geometry_method':'Ordinary mesh nodes, shared mesh data where applicable, evaluated curves/modifiers; no GPU instancing extension.','material_method':'Simple Principled PBR, original diffuse_color, roughness and metallic; procedural texture detail and native environment are not exported.'}

def main():
    started=time.perf_counter()
    scene=bpy.context.scene
    integration=integrate(scene)
    bpy.ops.file.pack_all()
    master=ROOT/'SkyTree_Master.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(master),compress=True)
    print('FINAL_MASTER_SAVED '+str(master),flush=True)
    # Everything below is temporary export-only memory; never save it to master.
    export_scene,objects,statistics=make_export_scene(scene)
    bpy.context.window.scene=export_scene
    for obj in objects:
        obj.select_set(True)
    if objects:
        bpy.context.view_layer.objects.active=objects[0]
    destination=ROOT/'exports'/'SkyTree_Base.glb'
    destination.parent.mkdir(parents=True,exist_ok=True)
    export_started=time.perf_counter()
    bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',use_selection=True,use_visible=True,use_renderable=True,use_active_scene=True,export_apply=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT',export_normals=True,export_texcoords=True,export_yup=True,export_draco_mesh_compression_enable=False,export_gpu_instances=False)
    statistics.update({'state':'Film_Base','state_frame':1,'blender_version':bpy.app.version_string,'export_seconds':round(time.perf_counter()-export_started,3),'integration_and_export_seconds':round(time.perf_counter()-started,3),'file':str(destination.relative_to(ROOT)),'file_size_bytes':destination.stat().st_size,'peak_rss_mb':(round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024),1) if resource else None),'integration':integration,'note':'实际导出生产记录；没有执行GLB重导入、重新打开验收或渲染复验。'})
    (ROOT/'export_stats.json').write_text(json.dumps(statistics,ensure_ascii=False,indent=2),encoding='utf-8')
    print('GLB_EXPORTED '+json.dumps(statistics,ensure_ascii=False),flush=True)

if __name__=='__main__':
    main()
