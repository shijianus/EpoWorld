"""Native non-neural guided surface filter for the actual rendered passes.

The installed Blender build returned an empty Cycles denoiser enum during
production. This uses its native bilateral compositor instead, with diffuse
albedo and surface-normal guidance. No external image generation is involved.
"""
import bpy


def apply():
    scene=bpy.context.scene;scene.use_nodes=True
    for layer in scene.view_layers:
        layer.use_pass_diffuse_color=True;layer.use_pass_normal=True
    tree=scene.node_tree;n=tree.nodes;l=tree.links
    source=next(x for x in n if x.type=='R_LAYERS')
    env=bpy.data.objects['ENV_Control'];env['surface_noise_filter']=1.0
    env.id_properties_ui('surface_noise_filter').update(min=0,max=1,description='非神經式雙邊渲染降噪：以原生反照率和法線保護材質與輪廓；0旁路，1完整。只影響原生合成。')
    guide=n.get('V7_Surface_Guide') or n.new('CompositorNodeMixRGB')
    guide.name='V7_Surface_Guide';guide.label='Diffuse albedo + normal guidance';guide.blend_type='MIX';guide.inputs[0].default_value=.35
    guide.location=(-520,60);l.new(source.outputs['DiffCol'],guide.inputs[1]);l.new(source.outputs['Normal'],guide.inputs[2])
    blur=n.get('V7_Surface_Bilateral') or n.new('CompositorNodeBilateralblur')
    blur.name='V7_Surface_Bilateral';blur.label='Native bilateral, no neural denoiser';blur.iterations=2;blur.sigma_color=.12;blur.sigma_space=3.
    blur.location=(-310,60);l.new(source.outputs['Image'],blur.inputs[0]);l.new(guide.outputs[0],blur.inputs[1])
    mix=n.get('V7_Surface_Filter_Mix') or n.new('CompositorNodeMixRGB')
    mix.name='V7_Surface_Filter_Mix';mix.blend_type='MIX';mix.location=(-80,-60)
    l.new(source.outputs['Image'],mix.inputs[1]);l.new(blur.outputs[0],mix.inputs[2])
    driver=mix.inputs[0].driver_add('default_value').driver
    while driver.variables:driver.variables.remove(driver.variables[0])
    v=driver.variables.new();v.name='f';v.type='SINGLE_PROP';v.targets[0].id=env;v.targets[0].data_path='["surface_noise_filter"]';driver.expression='f'
    comic=n.get('V5_Comic_Edge_Finish');comicmix=n.get('V5_Comic_Finish_Mix')
    if comic:l.new(mix.outputs[0],comic.inputs['Image'])
    if comicmix:l.new(mix.outputs[0],comicmix.inputs[1])
    return {'method':'NATIVE_BILATERAL_GUIDED','iterations':2,'sigma_color':.12,'sigma_space_pixels':3,
            'guidance':['Diffuse Color','Normal'],'control':'ENV_Control.surface_noise_filter','mix':1,
            'neural_denoising':False,'external_processing':False,
            'production_reason':'This Blender build rejected Cycles OPENIMAGEDENOISE because its denoiser enum is empty. Native compositor used instead.'}

