"""Author the final 30-second first-person route; Blender 4.3.2.

Run once after finalize_export.py, before producing the final walk video:
  blender -b SkyTree_Master.blend -P scripts/final_camera_route.py

This is a camera-authoring step, not an acceptance/reimport/render test. It
does not modify geometry, materials, environment animation or other cameras.
Frame 1 is preserved. The native master is saved with the final route and
scene-lit material viewport settings. Re-running replaces this same route.
"""
import bpy
import json
import math
from pathlib import Path

ROOT=Path(bpy.data.filepath).resolve().parent
START=2001
END=2720
FPS=24
HOLD_FRAMES=17  # 0.708 s at each of the two requested observation stops.
POINTS=[
    ((0,-44),(0,0,14.2)),
    ((0,-29),(0,0,14.5)),
    ((0,-24),(0,0,20)),
    ((6,-17),(0,0,13)),
    ((9,-9),(0,0,7)),
    ((4.2,-6.3),(0,-3,3.4)),  # Pass around the fence end, then approach doorway.
    ((0,-7.4),(0,0,2.7)),
    ((0,-4.9),(0,1,2.3)),
    ((0,-2.8),(-1.4,.6,1.7)),
    ((0,-.9),(0,2.9,2.2)),
    ((0,-2.6),(0,-8,2.0)),
    ((0,-5.5),(0,-12,2.0)),
    ((0,-10),(0,-30,4.0)),
]
HOLD_INDICES={2:'树冠观景停留',9:'室内停留与转身'}

def ground_h(x,y):
    r=math.sqrt(x*x+y*y)
    q=max(0,min(1,(r-35)/100))
    return 1.55*math.exp(-(r/34)**2)-1.55+q*(1.4*math.sin(x*.035)*math.cos(y*.029)+.6*math.sin(y*.06+x*.018))

def eye_z(x,y):
    if abs(x)<1.4 and y>-6.0:
        return 2.16
    if abs(x)<1.6 and -7.8<y<=-6:
        return 1.6+.56*max(0,min(1,(y+7.8)/1.8))
    return ground_h(x,y)+1.6

def smoothstep(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def short_arc(a,b):
    return a+(b-a+math.pi)%(2*math.pi)-math.pi

def move_fraction(t,duration):
    """Mostly uniform travel, with short cosine speed ramps at segment ends."""
    seconds=t*duration
    ramp=min(.22,duration*.18)
    if ramp<=0:
        return t
    distance_time=duration-ramp
    if seconds<ramp:
        return (.5*seconds-ramp/(2*math.pi)*math.sin(math.pi*seconds/ramp))/distance_time
    if seconds>duration-ramp:
        remain=duration-seconds
        return 1-(.5*remain-ramp/(2*math.pi)*math.sin(math.pi*remain/ramp))/distance_time
    return (seconds-ramp*.5)/distance_time

def author_samples():
    lengths=[math.hypot(POINTS[i+1][0][0]-POINTS[i][0][0],POINTS[i+1][0][1]-POINTS[i][0][1]) for i in range(len(POINTS)-1)]
    total=sum(lengths)
    moving_frames=END-START-HOLD_FRAMES*len(HOLD_INDICES)
    exact=[length/total*moving_frames for length in lengths]
    allocations=[max(1,math.floor(value)) for value in exact]
    residual=moving_frames-sum(allocations)
    for index in sorted(range(len(exact)),key=lambda i:exact[i]-allocations[i],reverse=True)[:residual]:
        allocations[index]+=1
    angles=[]
    for position,target in POINTS:
        x,y=position
        dx=target[0]-x; dy=target[1]-y; dz=target[2]-eye_z(x,y)
        yaw=math.atan2(dy,dx)
        if angles:
            yaw=short_arc(angles[-1][0],yaw)
        pitch=math.atan2(dz,math.hypot(dx,dy))
        angles.append((yaw,pitch))
    records=[]; movements=[]; stops=[]; arrivals={0:START}
    cursor=START
    # Position and orientation are generated separately. No interpolated target
    # can pass through the camera and flip its pitch at the indoor turnaround.
    for segment in range(len(lengths)):
        duration=allocations[segment]
        begin=cursor; finish=cursor+duration
        a=POINTS[segment][0]; b=POINTS[segment+1][0]
        yaw0,pitch0=angles[segment]; yaw1,pitch1=angles[segment+1]
        for frame in range(begin,finish+1):
            u=(frame-begin)/duration
            distance_mix=move_fraction(u,duration/FPS)
            x=a[0]+(b[0]-a[0])*distance_mix
            y=a[1]+(b[1]-a[1])*distance_mix
            if segment==max(HOLD_INDICES):
                # Turn smoothly across the indoor pause plus departure instead
                # of performing the entire half-turn in a 0.7-second stop.
                rotation_mix=smoothstep((HOLD_FRAMES+frame-begin)/(HOLD_FRAMES+duration))
            else:
                rotation_mix=smoothstep(u)
            yaw=yaw0+(yaw1-yaw0)*rotation_mix
            pitch=pitch0+(pitch1-pitch0)*rotation_mix
            records.append((frame,x,y,eye_z(x,y),yaw,pitch))
        movements.append({'segment':segment,'from_xy_m':list(a),'to_xy_m':list(b),'frames':[begin,finish],'distance_m':round(lengths[segment],5),'average_m_per_second':round(lengths[segment]/(duration/FPS),4)})
        cursor=finish
        arrivals[segment+1]=finish
        stop_index=segment+1
        if stop_index in HOLD_INDICES:
            start=cursor; stop=cursor+HOLD_FRAMES
            yaw,pitch=angles[stop_index]
            for frame in range(start,stop+1):
                if stop_index==max(HOLD_INDICES):
                    mix=smoothstep((frame-start)/(HOLD_FRAMES+allocations[9]))
                    hyaw=yaw+(angles[10][0]-yaw)*mix
                    hpitch=pitch+(angles[10][1]-pitch)*mix
                else:
                    hyaw,hpitch=yaw,pitch
                records.append((frame,b[0],b[1],eye_z(*b),hyaw,hpitch))
            stops.append({'waypoint':stop_index,'label':HOLD_INDICES[stop_index],'frames':[start,stop],'seconds':round(HOLD_FRAMES/FPS,6)})
            cursor=stop
    # At shared endpoints the following authored segment/hold supplies the same
    # position and continuous orientation, so retain its last definition.
    by_frame={item[0]:list(item) for item in records}
    ordered=[by_frame[frame] for frame in range(START,END+1)]
    # Preserve the original ground/step eye-height formula, easing only abrupt
    # switches between its pieces over a short window. This is a local camera
    # height treatment, not a change to terrain or the user's height-offset rig.
    raw=[item[3] for item in ordered]
    jumps=[i for i in range(1,len(raw)) if abs(raw[i]-raw[i-1])>.075]
    for index in jumps:
        lo=max(0,index-4); hi=min(len(raw)-1,index+4)
        for at in range(lo,hi+1):
            mix=smoothstep((at-lo)/(hi-lo))
            ordered[at][3]=raw[lo]+(raw[hi]-raw[lo])*mix
    note='30秒路线按各段水平距离分配移动时长；树冠与室内各停留约0.7秒。围栏绕行路点改为(4.2,-6.3)。视向采用端点yaw最短角/pitch插值，Euler Y固定0，室内停留至离开连贯转身；原分段眼高仅在跳变处做短窗平滑。此为路径设计，未运行碰撞验收。'
    meta={'camera':'FP_Start','frames':[START,END],'duration_seconds':30.0,'fps':FPS,'horizontal_path_length_m':round(total,5),'moving_duration_seconds':round(moving_frames/FPS,6),'average_moving_speed_m_per_second':round(total/(moving_frames/FPS),5),'stops':stops,'segments':movements,'eye_height_default_m':1.6,'eye_offset_object':'FP_Rig','eye_offset_property':'eye_height_offset','rotation_method':'continuous shortest-arc yaw plus pitch; Euler Y = 0; no animated look-at target','note':note,'source_script':'scripts/final_camera_route.py','height_transition_count_authored':len(jumps)}
    return ordered,arrivals,meta

def update_documentation(meta):
    timeline_path=ROOT/'timeline_manifest.json'
    timeline=json.loads(timeline_path.read_text(encoding='utf-8')) if timeline_path.exists() else {}
    timeline.setdefault('first_person_walk',{}).update(meta)
    timeline['walk_note']=meta['note']
    timeline_path.write_text(json.dumps(timeline,ensure_ascii=False,indent=2),encoding='utf-8')
    presets_path=ROOT/'presets.json'
    if presets_path.exists():
        presets=json.loads(presets_path.read_text(encoding='utf-8'))
        if isinstance(presets,list): presets={'presets':presets}
        presets['timeline']=timeline
        presets_path.write_text(json.dumps(presets,ensure_ascii=False,indent=2),encoding='utf-8')
    for filename in ['README.md','reference_manifest.json','presets.json','timeline_manifest.json']:
        path=ROOT/filename
        if path.exists():
            text=bpy.data.texts.get(filename) or bpy.data.texts.new(filename)
            text.clear(); text.write(path.read_text(encoding='utf-8'))
    start=bpy.data.texts.get('START_HERE_中文.txt')
    if start:
        content=start.as_string().split('\n最终漫游路线：')[0]
        content+='\n最终漫游路线：\n'+meta['note']+'\n'
        content+='总水平路程 %.2f 米，平均移动速度 %.2f 米/秒；2001–2720，24fps共720帧。\n'%(meta['horizontal_path_length_m'],meta['average_moving_speed_m_per_second'])
        content+='默认材质预览使用场景灯光与世界；ENV_Control环境状态可直接看到。\n'
        start.clear(); start.write(content)

def main():
    scene=bpy.context.scene
    scene.frame_set(1)
    fp=bpy.data.objects['FP_Start']
    original_location=fp.location.copy()
    original_rotation=fp.rotation_euler.copy()
    samples,arrivals,metadata=author_samples()
    action=fp.animation_data.action
    for curve in action.fcurves:
        if curve.data_path in ('location','rotation_euler'):
            for key in list(curve.keyframe_points)[::-1]:
                if START-.001<=key.co.x<=END+.001:
                    curve.keyframe_points.remove(key,fast=True)
            curve.update()
    fp.rotation_mode='XYZ'
    for frame,x,y,z,yaw,pitch in samples:
        fp.location=(x,y,z)
        # With camera -Z forward and Y up, this Euler construction has no roll.
        fp.rotation_euler=(math.pi*.5+pitch,0,yaw-math.pi*.5)
        fp.keyframe_insert('location',frame=frame,group='Final First Person Route')
        fp.keyframe_insert('rotation_euler',frame=frame,group='Final First Person Route')
    for curve in action.fcurves:
        if curve.data_path in ('location','rotation_euler'):
            for key in curve.keyframe_points:
                if START-.001<=key.co.x<=END+.001:
                    key.interpolation='LINEAR'
            curve.update()
    # Explicitly restore frame 1's authored camera pose without changing its keys.
    scene.frame_set(1)
    fp.location=original_location; fp.rotation_euler=original_rotation
    for marker in list(scene.timeline_markers):
        if marker.name.startswith('WALK'):
            scene.timeline_markers.remove(marker)
    for name,frame in [('WALK_Start',START),('WALK / 树冠观景停留',arrivals[2]),('WALK / 绕根',arrivals[4]),('WALK / 入口',arrivals[6]),('WALK / 主要室内',arrivals[8]),('WALK / 室内停留与转身',arrivals[9]),('WALK / 返回院落',arrivals[11]),('WALK_End',END)]:
        scene.timeline_markers.new(name,frame=frame)
    scene['camera_route_revision']='distance_timing_stable_yaw_pitch_v1'
    scene['camera_route_distance_m']=metadata['horizontal_path_length_m']
    scene['camera_route_note']=metadata['note']
    fp['walk_frame_start']=START; fp['walk_frame_end']=END
    scene.camera=fp
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                shading=area.spaces.active.shading
                shading.type='MATERIAL'
                shading.use_scene_lights=True
                shading.use_scene_world=True
    update_documentation(metadata)
    mesh_objects=[obj for obj in scene.objects if obj.type=='MESH']
    unique_meshes={obj.data.as_pointer():obj.data for obj in mesh_objects}
    stats={'stage':'final native scene immediately before save','blender_version':bpy.app.version_string,'render_engine_saved':scene.render.engine,'objects':len(scene.objects),'mesh_objects':len(mesh_objects),'unique_scene_meshes':len(unique_meshes),'unique_scene_mesh_polygons':sum(len(mesh.polygons) for mesh in unique_meshes.values()),'instance_mesh_polygons':sum(len(obj.data.polygons) for obj in mesh_objects),'saved_camera':'FP_Start','saved_frame':1,'first_person_route':metadata,'note':'直接记录正在保存的最终数据；未重新打开、导入或执行验收。'}
    (ROOT/'final_scene_stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
    print('FINAL_CAMERA_ROUTE_SAVED '+json.dumps(stats,ensure_ascii=False),flush=True)

if __name__=='__main__':
    main()
