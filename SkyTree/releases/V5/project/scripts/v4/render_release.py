"""Actual V4 delivery rendering from the saved native Master (no file save).

blender -b SkyTree_Master.blend -t 6 -P scripts/v4/render_release.py -- --job keys
Jobs: keys, presets, neutral, hero8k, walk, transitions.
Video previews use their recorded production FPS, not a claimed 8K60 benchmark.
"""
import bpy,json,time,sys,argparse,subprocess,shutil,resource
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'previews_v4';OUT.mkdir(exist_ok=True)
parser=argparse.ArgumentParser();parser.add_argument('--job',required=True);args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.context.scene;report_path=ROOT/'reports/v4'/('media_'+args.job+'.json')
report=json.loads(report_path.read_text()) if report_path.exists() else {'version':'V4','source_blend':'SkyTree_Master.blend','blender_version':bpy.app.version_string,'items':[],'notes':['All images/video frames are rendered directly from the delivered V4 native scene.','A saved 7680x4320 size and 60fps timeline are distinct from measured runtime performance.','No AI images, film frames, upscaled images or old-release renders stand in for V4 previews.']}
def save_item(item):
    item.update({'release_version':'V4','status':'reported_complete','path':item['file'],'actual_blender_render':True,'source_blend':'SkyTree_Master.blend','file_bytes':(ROOT/item['file']).stat().st_size,'peak_rss_mib':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)})
    report['items']=[x for x in report['items'] if x['file']!=item['file']]+[item]
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('V4_MEDIA '+json.dumps(item,ensure_ascii=False),flush=True)
def setup(width,height,engine='CYCLES',samples=8):
    s['_v4_requested_samples']=samples
    s.render.engine=engine;s.render.resolution_x=width;s.render.resolution_y=height;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=30;s.render.film_transparent=False;s.render.use_persistent_data=True
    if hasattr(s.render,'use_motion_blur'):s.render.use_motion_blur=False
    if engine=='BLENDER_WORKBENCH':
        s.use_nodes=False;s.display.render_aa='8';sh=s.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=False;sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_specular_highlight=False;sh.background_type='VIEWPORT';sh.background_color=(.115,.155,.18);s.view_settings.view_transform='Standard';s.view_settings.exposure=0
        for n in ['ENV_SKY_WEATHER','SPECIAL_LIGHTS','REF']:bpy.data.collections[n].hide_render=True
    elif engine=='CYCLES':
        s.cycles.device='CPU';s.cycles.samples=samples;s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.transmission_bounces=2;s.cycles.transparent_max_bounces=4;s.cycles.volume_bounces=1
        s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.08
        try:s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.use_denoising=True
        except (TypeError,ValueError):s.cycles.use_denoising=False;s.cycles.samples=samples
    else:
        if hasattr(s,'eevee'):
            s.eevee.taa_render_samples=samples
            if hasattr(s.eevee,'use_raytracing'):s.eevee.use_raytracing=False
            if hasattr(s.eevee,'volumetric_samples'):s.eevee.volumetric_samples=16
            if hasattr(s.eevee,'volumetric_tile_size'):s.eevee.volumetric_tile_size='16'
            if hasattr(s.eevee,'shadow_ray_count'):s.eevee.shadow_ray_count=1
            if hasattr(s.eevee,'shadow_step_count'):s.eevee.shadow_step_count=4
def still(filename,camera,frame=1,label='',kind='key'):
    path=OUT/(filename+'.png')
    if path.is_file() and any(x['file']==str(path.relative_to(ROOT)) for x in report.get('items',[])):
        print('V4_REUSE_COMPLETED_MEDIA',filename,flush=True);return
    s.frame_set(frame);s.camera=bpy.data.objects[camera];s.render.filepath=str(path);start=time.monotonic();bpy.ops.render.render(write_still=True)
    save_item({'file':str(path.relative_to(ROOT)),'label':label,'kind':kind,'camera':camera,'frame':frame,'width':s.render.resolution_x,'height':s.render.resolution_y,'engine':s.render.engine,'production_seconds':round(time.monotonic()-start,3),'media_type':'image','render_samples':s.cycles.samples if s.render.engine=='CYCLES' else (s.eevee.taa_render_samples if s.render.engine=='BLENDER_EEVEE_NEXT' else s.display.render_aa),'neutral_geometry_preview':kind=='structure'})
def movie(name,camera,first,last,seconds,fps,engine='BLENDER_WORKBENCH',width=1280,height=720):
    path=OUT/(name+'.mp4')
    if path.is_file() and any(x['file']==str(path.relative_to(ROOT)) for x in report.get('items',[])):
        print('V4_REUSE_COMPLETED_MEDIA',name,flush=True);return
    setup(width,height,engine,4)
    if engine=='BLENDER_WORKBENCH':s.display.render_aa='FXAA'
    folder=OUT/('_frames_'+name);folder.mkdir(exist_ok=True);count=round(seconds*fps);start=time.monotonic();resumed_frames=0
    for i in range(count):
        output=folder/('frame_%04d.png'%i)
        if output.is_file():
            resumed_frames+=1;print('V4_REUSE_RENDERED_FRAME',name,i+1,flush=True);continue
        frame=round(first+(last-first)*i/max(1,count-1));s.frame_set(frame);s.camera=bpy.data.objects[camera];s.render.filepath=str(output);bpy.ops.render.render(write_still=True)
        print('V4_VIDEO_FRAME',name,i+1,count,round(time.monotonic()-start,2),flush=True)
    subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-framerate',str(fps),'-i',str(folder/'frame_%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-movflags','+faststart',str(path)],check=True)
    save_item({'file':str(path.relative_to(ROOT)),'label':name,'kind':'animation','camera':camera,'frame_range':[first,last],'width':width,'height':height,'engine':engine,'fps':fps,'frames':count,'duration_seconds':seconds,'production_seconds':round(time.monotonic()-start,3),'resumed_frames':resumed_frames,'media_type':'video','native_source_fps':60,'playback_speed':round((last-first+1)/60/seconds,4),'render_samples':s.cycles.samples if s.render.engine=='CYCLES' else (s.eevee.taa_render_samples if s.render.engine=='BLENDER_EEVEE_NEXT' else s.display.render_aa),'preview_scope':'Actual native geometry navigation; Workbench material/studio lighting.' if engine=='BLENDER_WORKBENCH' else 'Actual animated native environment.'})
    shutil.rmtree(folder)
if args.job=='keys':
    setup(1920,1080,'BLENDER_WORKBENCH')
    for name,cam,label in [('04_Environment_Overview','V4_Overview','完整樹冠與環境'),('03_Main_Interior','V4_Interior','主活動空間與牆窗接合'),('01_FirstPerson_Approach','V4_FirstPerson_Approach','第一人稱接近天空樹'),('02_UnderCanopy_Entrance','V4_UnderCanopy','樹下枝葉與樹屋'),('05_Timber_Detail','V4_House_Detail','承梁、斜撐與有層次的屋面'),('06_Interior_Living_Area','V4_Interior_Detail','沙發、茶桌與家具擺布')]:still(name,cam,label=label)
elif args.job=='presets':
    setup(960,540,samples=12)
    for index,name in enumerate(['Film_Base','Spring_Morning','Summer_Day','Autumn_Sunset','Winter_Snow','Clear_Night','Cloudy_Day','Mist_Morning','Rain_After','Film_LightsOn']):still('preset_'+name,'V4_Overview',1+index*100,name,'preset')
elif args.job=='neutral':
    setup(1280,720,'BLENDER_WORKBENCH');s.display.shading.color_type='SINGLE';s.display.shading.single_color=(.57,.62,.59)
    for name,cam,label in [('neutral_front','V4_Overview','中性材質完整前景'),('neutral_back','V4_Structure_Rear','中性材質背面'),('neutral_house','V4_House_Detail','樹屋構造'),('neutral_interior','V4_Interior','室內層次'),('neutral_under_canopy','V4_UnderCanopy','樹冠仰視')]:still(name,cam,label=label,kind='structure')
elif args.job=='hero8k':
    import runpy
    runpy.run_path(str(ROOT/'scripts/v4/render_8k_tiles.py'),run_name='__main__')
    subprocess.run(['python3',str(ROOT/'scripts/v4/stitch_8k_tiles.py')],check=True)
elif args.job=='walk':movie('SkyTree_V4_FirstPerson_Walk','FP_Start',5001,7400,20,12)
elif args.job=='transitions':
    for name,first,last in [('DayNight',2501,3101),('Seasons',3251,3851),('SpecialLights',4001,4601)]:movie('SkyTree_V4_'+name,'V4_Overview',first,last,8,6,'CYCLES',480,270)
else:raise ValueError(args.job)
