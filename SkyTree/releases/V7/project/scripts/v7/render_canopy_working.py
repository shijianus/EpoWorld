"""Two working production images of the authored canopy checkpoint.
These never enter the final V7 gallery; final media is rendered from Master.
"""
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts/v7'))
import install_surface_filter
install_surface_filter.apply();bpy.data.objects['ENV_Control']['illustration_finish']=.35
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.use_denoising=False
scene.cycles.samples=16;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=3;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=1;scene.cycles.volume_bounces=1
scene.render.resolution_x=960;scene.render.resolution_y=540;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.threads_mode='FIXED';scene.render.threads=8
scene.camera=bpy.data.objects['V5_Approach'];out=ROOT.parent/'working';out.mkdir(exist_ok=True)
for label,frame in [('Canopy_Base_SurfaceCover',1)]:
    scene.frame_set(frame);scene.render.filepath=str(out/(label+'.png'))
    bpy.ops.render.render(write_still=True);print('V7_WORKING_IMAGE',label,flush=True)
