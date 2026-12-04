"""One working image for the reference interior; not a final-gallery claim."""
import bpy
from pathlib import Path
root=Path(__file__).resolve().parents[2];out=root.parent/'working';out.mkdir(exist_ok=True)
s=bpy.context.scene;s.frame_set(1);s.camera=bpy.data.objects['V7_Interior']
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.use_denoising=False;s.cycles.samples=32;s.cycles.use_adaptive_sampling=False
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=1;s.cycles.volume_bounces=1
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.threads_mode='FIXED';s.render.threads=8;s.render.image_settings.file_format='PNG'
s.render.filepath=str(out/'Interior_Reference_First.png');bpy.ops.render.render(write_still=True)
print('V7_INTERIOR_WORKING_COMPLETE',flush=True)
