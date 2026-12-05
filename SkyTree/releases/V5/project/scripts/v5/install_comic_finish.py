"""Save an editable, modest native painterly finishing node before final media.

Blender 4.3.2's anisotropic Kuwahara filter is a deterministic compositor
operation. It uses only the actual rendered pixels, no generated image assets.
ENV_Control.illustration_finish=0 provides the untouched render before Glare.
"""
import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
scene=bpy.context.scene;scene.use_nodes=True;tree=scene.node_tree
env=bpy.data.objects['ENV_Control'];env['illustration_finish']=1.0
env.id_properties_ui('illustration_finish').update(min=0,max=1,description='原生邊緣保留漫畫平滑；0為原始像素，1為完整輕量筆觸。僅合成器，不改模型。')
source=next(node for node in tree.nodes if node.type=='R_LAYERS')
destinations=[link.to_socket for link in list(source.outputs['Image'].links) if link.to_node.name not in ('V5_Comic_Edge_Finish','V5_Comic_Finish_Mix')]
node=tree.nodes.get('V5_Comic_Edge_Finish') or tree.nodes.new('CompositorNodeKuwahara')
node.name='V5_Comic_Edge_Finish';node.label='V5 · subtle painterly surface / no AI';node.variation='ANISOTROPIC'
node.inputs['Size'].default_value=3.;node.uniformity=2;node.sharpness=.72;node.eccentricity=.65;node.use_high_precision=True
node.location=(-100,160)
mix=tree.nodes.get('V5_Comic_Finish_Mix') or tree.nodes.new('CompositorNodeMixRGB');mix.name='V5_Comic_Finish_Mix';mix.blend_type='MIX';mix.location=(120,160)
tree.links.new(source.outputs['Image'],node.inputs['Image']);tree.links.new(source.outputs['Image'],mix.inputs[1]);tree.links.new(node.outputs['Image'],mix.inputs[2])
driver=mix.inputs[0].driver_add('default_value').driver
while driver.variables:driver.variables.remove(driver.variables[0])
var=driver.variables.new();var.name='f';var.type='SINGLE_PROP';var.targets[0].id=env;var.targets[0].data_path='["illustration_finish"]';driver.expression='f'
for socket in destinations:tree.links.new(mix.outputs[0],socket)
scene['V5_Illustration_Finish']='Native anisotropic Kuwahara, 3px; edge-preserving surface smoothing before Glare; ENV_Control.illustration_finish 0–1. This is not neural denoising or image generation.'
for name in ('release_notes_v5.json','reference_manifest_v5_addendum.json'):
 txt=bpy.data.texts.get(name)
 if txt:bpy.data.texts.remove(txt)
native=json.loads((ROOT/'native_scene_v5.json').read_text());native['environment_parameters']['illustration_finish']=1.
native['compositor_finish']={'node':node.name,'method':'ANISOTROPIC_KUWAHARA','size_pixels':3,'mix':1,'before_glare':True,'ai_generated':False,'scope':'Native finishing only; GLB and WebGL remain unfiltered real geometry.'}
(ROOT/'native_scene_v5.json').write_text(json.dumps(native,ensure_ascii=False,indent=2)+'\n')
txt=bpy.data.texts.get('native_scene_v5.json');txt.clear();txt.write(json.dumps(native,ensure_ascii=False,indent=2))
scene.frame_set(1);scene.camera=bpy.data.objects['FP_Start'];scene.render.engine='BLENDER_EEVEE_NEXT'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
print('V5_NATIVE_COMIC_FINISH_SAVED',flush=True)
