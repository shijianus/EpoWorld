"""Save reusable native environment preset Actions; Blender 4.3.2.

  blender -b SkyTree_Master.blend -P scripts/create_native_preset_actions.py

Creates ENV_PRESET__<name> Action datablocks with constant parameter channels
at frames 1 and 3241. Users can select them in the Action Editor and play the
same FP_Start route without executing Python. No scene/model copies are made.
The authored all-state timeline Action is retained as ENV_Timeline_All_States
and is restored at frame 1 before saving. This is a data-authoring step only;
it performs no render, reopening, import or acceptance test.
"""
import bpy
import json
from pathlib import Path

ROOT=Path(bpy.data.filepath).resolve().parent
TIMELINE_ACTION='ENV_Timeline_All_States'
KEY_FRAMES=(1,3241)

def main():
    scene=bpy.context.scene
    control=bpy.data.objects['ENV_Control']
    control.animation_data_create()
    timeline=control.animation_data.action
    if timeline is None or timeline.name.startswith('ENV_PRESET__'):
        timeline=bpy.data.actions.get(TIMELINE_ACTION) or bpy.data.actions.get('ENV_Presets_And_Continuous_Demos')
    timeline.name=TIMELINE_ACTION
    timeline.use_fake_user=True
    timeline['usage']='全部时间线预设与连续演示；帧1默认Film_Base，2001–2720为基准环境漫游。'
    preset_path=ROOT/'presets.json'
    content=json.loads(preset_path.read_text(encoding='utf-8'))
    package=content if isinstance(content,dict) else {'presets':content,'timeline':{}}
    presets=package['presets']
    action_mapping={}
    manifests=[]
    for preset in presets:
        name='ENV_PRESET__'+preset['name']
        action=bpy.data.actions.get(name)
        if action is None:
            action=bpy.data.actions.new(name)
        else:
            # A repeated production invocation updates these same named data
            # blocks, without accumulating duplicate preset actions.
            for curve in list(action.fcurves):
                action.fcurves.remove(curve)
        action.use_fake_user=True
        parameters=preset['parameters']
        for parameter,value in parameters.items():
            curve=action.fcurves.new(data_path='["%s"]'%parameter,action_group='ENV Constant Parameters')
            curve.keyframe_points.add(2)
            for key,frame in zip(curve.keyframe_points,KEY_FRAMES):
                key.co=(frame,float(value))
                key.interpolation='CONSTANT'
                key.type='KEYFRAME'
            curve.extrapolation='CONSTANT'
            curve.update()
        action['preset_name']=preset['name']
        action['evidence']=preset.get('evidence','')
        action['usage']='选择ENV_Control后，在Dope Sheet > Action Editor下拉列表关联本动作；播放2001–2720即可复用第一人称路线。'
        preset['native_action']=name
        preset['native_action_keyframes']=list(KEY_FRAMES)
        preset['reusable_walk_frames']=[2001,2720]
        action_mapping[preset['name']]=name
        manifests.append({'preset':preset['name'],'native_action':name,'constant_parameter_count':len(parameters),'keyframes':list(KEY_FRAMES),'use_fake_user':True,'walk_frames':[2001,2720],'evidence':preset.get('evidence','')})
    mapping=package.setdefault('timeline',{})
    mapping['environment_timeline_action']=TIMELINE_ACTION
    mapping['native_preset_actions']=action_mapping
    mapping['native_preset_action_keyframes']=list(KEY_FRAMES)
    mapping['native_preset_usage']='选择ENV_Control，在Action Editor下拉框选择ENV_PRESET__状态名，播放2001–2720；返回ENV_Timeline_All_States并跳到帧1恢复默认。'
    preset_path.write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding='utf-8')
    timeline_path=ROOT/'timeline_manifest.json'
    timeline_doc=json.loads(timeline_path.read_text(encoding='utf-8')) if timeline_path.exists() else {}
    for field in ('environment_timeline_action','native_preset_actions','native_preset_action_keyframes','native_preset_usage'):
        timeline_doc[field]=mapping[field]
    timeline_path.write_text(json.dumps(timeline_doc,ensure_ascii=False,indent=2),encoding='utf-8')
    env_path=ROOT/'scripts'/'environment_controls.json'
    if env_path.exists():
        environment=json.loads(env_path.read_text(encoding='utf-8'))
        environment['environment_timeline_action']=TIMELINE_ACTION
        environment['native_preset_actions']=action_mapping
        environment['native_preset_action_keyframes']=list(KEY_FRAMES)
        env_path.write_text(json.dumps(environment,ensure_ascii=False,indent=2),encoding='utf-8')
    native_manifest={'timeline_action':TIMELINE_ACTION,'default_action_after_save':TIMELINE_ACTION,'default_frame_after_save':1,'presets':manifests,'method':'Native constant FCurves on ENV_Control custom properties; no Python handler, new scene or model duplication.'}
    (ROOT/'preset_actions_manifest.json').write_text(json.dumps(native_manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    control['native_preset_usage']=mapping['native_preset_usage']
    control.animation_data.action=timeline
    scene.frame_set(1)
    scene['environment_timeline_action']=TIMELINE_ACTION
    scene['native_environment_preset_count']=len(manifests)
    for filename in ['README.md','reference_manifest.json','presets.json','timeline_manifest.json','preset_actions_manifest.json']:
        path=ROOT/filename
        if path.exists():
            text=bpy.data.texts.get(filename) or bpy.data.texts.new(filename)
            text.clear(); text.write(path.read_text(encoding='utf-8'))
    if env_path.exists():
        text=bpy.data.texts.get('environment_controls.json') or bpy.data.texts.new('environment_controls.json')
        text.clear(); text.write(env_path.read_text(encoding='utf-8'))
    start=bpy.data.texts.get('START_HERE_中文.txt')
    if start:
        text=start.as_string().split('\n原生环境预设动作：')[0]
        text+='\n原生环境预设动作：\n选择ENV_Control，在Dope Sheet > Action Editor下拉框选择ENV_PRESET__Winter_Snow等动作，播放2001–2720即可复用同一路线。\n返回ENV_Timeline_All_States并跳到帧1恢复默认基准及全部时间线演示。\n十个预设是原生Action数据块，不需要运行脚本；没有创建模型或场景副本。\n'
        start.clear(); start.write(text)
    stats_path=ROOT/'final_scene_stats.json'
    if stats_path.exists():
        statistics=json.loads(stats_path.read_text(encoding='utf-8'))
        statistics['native_environment_preset_count']=len(manifests)
        statistics['native_environment_preset_actions']=action_mapping
        statistics['environment_timeline_action']=TIMELINE_ACTION
        statistics['saved_frame']=1
        stats_path.write_text(json.dumps(statistics,ensure_ascii=False,indent=2),encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
    print('NATIVE_ENVIRONMENT_PRESET_ACTIONS_SAVED '+json.dumps(native_manifest,ensure_ascii=False),flush=True)

if __name__=='__main__':
    main()
