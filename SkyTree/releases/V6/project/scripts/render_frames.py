"""Render deliverable images/videos directly from SkyTree_Master.blend.

Example (Blender 4.3.2):
  blender -b SkyTree_Master.blend -P scripts/render_frames.py -- --job keys
  blender -b SkyTree_Master.blend -P scripts/render_frames.py -- --job presets
  blender -b SkyTree_Master.blend -P scripts/render_frames.py -- --job walk --video-step 2
  blender -b SkyTree_Master.blend -P scripts/render_frames.py -- --job transitions --video-step 4
  blender -b SkyTree_Master.blend -P scripts/render_frames.py -- --job walk --engine CYCLES

Rendering is delivery production, not an acceptance or regression test. The
loaded .blend is not overwritten. Intermediate frames are deleted after a
successful video encode unless --keep-frames is passed. Requires ffmpeg for
video encoding; no network or downloaded assets are used.
"""
import argparse
import bpy
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

PRESETS = [('Film_Base',1),('Spring_Morning',41),('Summer_Day',81),('Autumn_Sunset',121),('Winter_Snow',161),('Clear_Night',201),('Cloudy_Day',241),('Mist_Morning',281),('Rain_After',321),('Film_LightsOn',361)]
KEY_VIEWS = [
    ('01_FirstPerson_Approach','FP_Start',1),
    ('02_UnderCanopy_Entrance','View_UnderCanopy',1),
    ('03_Main_Interior','FP_Interior',1),
    ('04_Environment_Overview','Overview',1),
]
DEMOS = [
    ('DayNight_Cycle','Overview',1001,1241),
    ('Seasons_Cycle','Overview',1301,1541),
    ('Special_Lights','Overview',1601,1841),
]

def configure_render(scene,width,height,samples,engine='BLENDER_EEVEE_NEXT',video=False):
    scene.render.engine=engine
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.compression=25
    scene.render.film_transparent=False
    scene['_delivery_requested_samples']=samples
    scene['_delivery_video_mode']=video
    scene.render.use_persistent_data=True
    if hasattr(scene.render,'use_motion_blur'):
        scene.render.use_motion_blur=False
    if engine=='CYCLES':
        scene.cycles.device='CPU'
        scene.cycles.samples=samples
        scene.cycles.use_denoising=True
        scene['_delivery_denoising_available']=True
        try:
            scene.cycles.denoiser='OPENIMAGEDENOISE'
        except (TypeError,ValueError):
            scene.cycles.use_denoising=False
            scene['_delivery_denoising_available']=False
            print('PRODUCTION_NOTE: This Blender build exposes no CPU denoiser; rendering without denoising.',flush=True)
        scene.cycles.max_bounces=4
        scene.cycles.diffuse_bounces=2
        scene.cycles.glossy_bounces=2
        scene.cycles.transmission_bounces=2
        scene.cycles.transparent_max_bounces=4
        scene.cycles.volume_bounces=1
        scene.cycles.use_adaptive_sampling=True
        scene.cycles.adaptive_threshold=.12 if video else .05
        scene.cycles.light_sampling_threshold=.01
        if hasattr(scene.cycles,'use_light_tree'): scene.cycles.use_light_tree=True
    elif hasattr(scene,'eevee'):
        if hasattr(scene.eevee,'taa_render_samples'): scene.eevee.taa_render_samples=samples
        if hasattr(scene.eevee,'volumetric_samples'): scene.eevee.volumetric_samples=(8 if samples<=4 else 16) if video else 32
        if hasattr(scene.eevee,'volumetric_shadow_samples'): scene.eevee.volumetric_shadow_samples=8
        if hasattr(scene.eevee,'volumetric_tile_size'): scene.eevee.volumetric_tile_size='16' if video else '8'
        if hasattr(scene.eevee,'use_raytracing'): scene.eevee.use_raytracing=False
        if hasattr(scene.eevee,'shadow_resolution_scale'): scene.eevee.shadow_resolution_scale=.5 if video else 1.0
        if hasattr(scene.eevee,'shadow_ray_count'): scene.eevee.shadow_ray_count=1
        if hasattr(scene.eevee,'shadow_step_count'): scene.eevee.shadow_step_count=2 if video else 6
        if video:
            for obj in scene.objects:
                if obj.type=='LIGHT':
                    if hasattr(obj.data,'use_shadow_jitter'): obj.data.use_shadow_jitter=False
                    if hasattr(obj.data,'shadow_maximum_resolution'): obj.data.shadow_maximum_resolution=max(.004,obj.data.shadow_maximum_resolution)

def render_one(scene,camera,frame,path,metadata):
    scene.frame_set(frame)
    # Frame evaluation can update a preview_quality-driven sample setting.
    # Delivery settings are applied after that evaluation, immediately before
    # rendering, so the requested still/video production cost is preserved.
    samples=int(scene.get('_delivery_requested_samples',32))
    if scene.render.engine=='CYCLES':
        scene.cycles.samples=samples
        scene.cycles.use_denoising=bool(scene.get('_delivery_denoising_available',False))
    elif hasattr(scene,'eevee'):
        if hasattr(scene.eevee,'taa_render_samples'): scene.eevee.taa_render_samples=samples
        if hasattr(scene.eevee,'volumetric_samples'): scene.eevee.volumetric_samples=32
        if hasattr(scene.eevee,'volumetric_shadow_samples'): scene.eevee.volumetric_shadow_samples=8
        if hasattr(scene.eevee,'use_raytracing'): scene.eevee.use_raytracing=False
    scene.camera=bpy.data.objects[camera]
    scene.render.filepath=str(path)
    start=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    elapsed=time.perf_counter()-start
    metadata.append({'file':str(path.name),'camera':camera,'source_frame':frame,'width':scene.render.resolution_x,'height':scene.render.resolution_y,'seconds':round(elapsed,3)})
    print('SKYTREE_RENDER '+json.dumps(metadata[-1]),flush=True)

def make_video(scene,name,camera,start_frame,end_frame,step,output,args,metadata):
    sequence=output/'frame_sequences'/name
    sequence.mkdir(parents=True,exist_ok=True)
    frames=list(range(start_frame,end_frame+1,step))
    configure_render(scene,1280,720,args.video_samples,args.engine,video=True)
    begin=time.perf_counter()
    # Mute only the quality keyframe channel in an in-memory action copy.
    # All actual time, season, lamp, wind and weather channels stay animated.
    # The master file is never saved by this delivery-production script.
    control=bpy.data.objects.get('ENV_Control')
    original_action=None; temporary_action=None
    if control and control.animation_data and control.animation_data.action:
        original_action=control.animation_data.action
        temporary_action=original_action.copy()
        temporary_action.name='DELIVERY_Preview_Quality_Action'
        for curve in temporary_action.fcurves:
            if curve.data_path=='["preview_quality"]':
                curve.mute=True
        control.animation_data.action=temporary_action
        control['preview_quality']=0.0
    scene.camera=bpy.data.objects[camera]
    scene.frame_start=start_frame; scene.frame_end=end_frame; scene.frame_step=step
    scene.render.filepath=str(sequence/'frame_')
    scene.render.use_file_extension=True
    scene.render.use_overwrite=not args.resume
    scene.render.use_placeholder=False
    scene.frame_set(start_frame)
    # Apply sample count after evaluating the first frame. No handler is needed:
    # sample counts do not have animation drivers in the delivered master.
    if scene.render.engine=='CYCLES': scene.cycles.samples=args.video_samples
    elif hasattr(scene,'eevee') and hasattr(scene.eevee,'taa_render_samples'): scene.eevee.taa_render_samples=args.video_samples
    print('SKYTREE_ANIMATION_START '+json.dumps({'video':name,'engine':scene.render.engine,'start':start_frame,'end':end_frame,'step':step,'frames':len(frames),'samples':args.video_samples,'postprocess':'FFmpeg hqdn3d light spatial/temporal denoise; no generated or interpolated frames'}),flush=True)
    try:
        # One continuous render job retains renderer initialization and eligible
        # scene data across frames; each output is still an actual 3D render.
        bpy.ops.render.render(animation=True)
    finally:
        if control and original_action:
            control.animation_data.action=original_action
            if temporary_action and temporary_action.users==0:
                bpy.data.actions.remove(temporary_action)
    fps=24/step
    target=output/(name+'.mp4')
    subprocess.run([args.ffmpeg,'-y','-framerate',str(fps),'-pattern_type','glob','-i',str(sequence/'frame_*.png'),'-vf','hqdn3d=1.2:1.2:2.4:2.4','-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],check=True)
    metadata.append({'file':target.name,'camera':camera,'engine':scene.render.engine,'source_frames':[start_frame,end_frame],'sampled_source_frames':[frames[0],frames[-1]],'source_step':step,'width':1280,'height':720,'fps':fps,'rendered_frames':len(frames),'duration_seconds':round(len(frames)/fps,3),'production_seconds':round(time.perf_counter()-begin,3),'render_method':'single animation=True call; persistent data enabled; real material/light/environment animation','preview_quality':0,'samples':args.video_samples,'postprocess':'FFmpeg hqdn3d light spatial/temporal denoise; no generated or interpolated frames'})
    if not args.keep_frames:
        shutil.rmtree(sequence)

def main():
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    parser=argparse.ArgumentParser()
    parser.add_argument('--job',choices=['all','keys','presets','weather','walk','transitions','daynight','seasons','lights'],default='all')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--engine',choices=['CYCLES','BLENDER_EEVEE_NEXT'],default='BLENDER_EEVEE_NEXT')
    parser.add_argument('--still-samples',type=int)
    parser.add_argument('--video-samples',type=int)
    parser.add_argument('--video-step',type=int,default=2)
    parser.add_argument('--ffmpeg',default='ffmpeg')
    parser.add_argument('--keep-frames',action='store_true')
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args(argv)
    if args.still_samples is None: args.still_samples=24 if args.engine=='CYCLES' else 32
    if args.video_samples is None: args.video_samples=8 if args.engine=='CYCLES' else 4
    output=args.output or Path(bpy.data.filepath).resolve().parent/'previews'
    output.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    metadata=[]
    if args.job in ('all','keys'):
        configure_render(scene,1920,1080,args.still_samples,args.engine)
        for name,camera,frame in KEY_VIEWS:
            # Fallback is the same project's separately saved entrance camera.
            if camera=='View_UnderCanopy' and camera not in bpy.data.objects:
                camera='FP_Entrance'
            render_one(scene,camera,frame,output/(name+'.png'),metadata)
    if args.job in ('all','presets','weather'):
        configure_render(scene,960,540,args.still_samples,args.engine)
        folder=output/'presets'; folder.mkdir(exist_ok=True)
        for name,frame in PRESETS:
            if args.job=='weather' and name not in ('Winter_Snow','Rain_After'):
                continue
            render_one(scene,'Overview',frame,folder/(name+'.png'),metadata)
    if args.job in ('all','walk'):
        make_video(scene,'FirstPerson_Walk','FP_Start',2001,2720,args.video_step,output,args,metadata)
    if args.job in ('all','transitions','daynight','seasons','lights'):
        selected={'daynight':'DayNight_Cycle','seasons':'Seasons_Cycle','lights':'Special_Lights'}.get(args.job)
        for name,camera,start,end in DEMOS:
            if selected and name!=selected: continue
            make_video(scene,name,camera,start,end,args.video_step,output,args,metadata)
    report={'source_blend':Path(bpy.data.filepath).name,'blender_version':bpy.app.version_string,'engine':scene.render.engine,'device':'CPU' if scene.render.engine=='CYCLES' else 'runtime EEVEE graphics device','job':args.job,'still_samples':args.still_samples,'video_samples':args.video_samples,'items':metadata,'note':'所有图像均由所载入的最终 Blender 工程实际渲染；此脚本不保存覆盖主工程。连续动画生产避免逐帧重新初始化；实际加速幅度未作对比测试，不承诺交互帧率。'}
    (output/('render_production_'+args.job+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':
    main()
