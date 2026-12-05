"""Produce the requested six neutral-shape checkpoint views; no acceptance tests."""
import bpy,json,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'previews'/'neutral';out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.eevee.taa_render_samples=16
ld=bpy.data.lights.new('Neutral_Directional','SUN');ld.energy=2.2;ob=bpy.data.objects.new('Neutral_Directional',ld);s.collection.objects.link(ob);ob.rotation_euler=(.45,-.4,-.5)
result=[]
for n in ['Neutral_Front','Neutral_Back','Neutral_Side','Neutral_Top','FP_Start','FP_Entrance']:
 s.camera=bpy.data.objects[n];s.render.filepath=str(out/(n+'.png'));t=time.time();bpy.ops.render.render(write_still=True);result.append({'file':n+'.png','seconds':round(time.time()-t,2),'resolution':[960,540]})
(out/'production.json').write_text(json.dumps({'source':'checkpoints/01_Complete_Form_Neutral.blend','items':result},indent=2))
