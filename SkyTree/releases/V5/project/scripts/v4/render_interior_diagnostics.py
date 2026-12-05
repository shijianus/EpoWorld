"""Make a separate V4 interior diagnostic .blend and three bounded views.

The final Master is never overwritten.  These are isolated interior/interface
views, not final project renders; exterior foliage/terrain are omitted only
from the diagnostic scene.  Full original scene data remains in the copy.
"""
import bpy, importlib.util, json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=root/'reports/v4';out.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('refine_interior_v4',root/'scripts/v4/refine_interior.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
report=module.apply()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Interior_Refinement_Diagnostic.blend'),compress=True)
print('SAVED_INDEPENDENT_INTERIOR_COPY',flush=True)
master=bpy.context.scene
scene=bpy.data.scenes.new('V4_Interior_Diagnostic_Only')
scene.collection.children.link(bpy.data.collections['INTERIOR'])
for ob in master.objects:
    if ob.name=='SkyTree_MainTrunk_Hollow' or ob.name.startswith(('V3_Window_','Window_Round_Frame_','Window_Glazing_','Window_Mullion_','V3_Entry_')):
        scene.collection.objects.link(ob)
scene.world=bpy.data.worlds.new('V4_Interior_Diagnostic_World');scene.world.color=(.16,.17,.16)
bpy.context.window.scene=scene
scene.frame_set(1)
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=1000;scene.render.resolution_y=760;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.film_transparent=False;scene.use_nodes=False;scene.display.render_aa='8'
sh=scene.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=False
sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_specular_highlight=False
sh.background_type='WORLD'
scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0;scene.view_settings.gamma=1
views=[('interior_living_after',(0,-2.95,2.225),(-.4,.8,2.2),21),
       ('interior_ceiling_after',(0,-2.7,2.225),(0,.4,5.40),18),
       ('interior_entry_after',(.2,1.6,2.225),(0,-4,2.50),20)]
items=[]
for name,loc,target,lens in views:
    data=bpy.data.cameras.new(name);data.lens=lens;data.clip_start=.04;data.clip_end=200
    camera=bpy.data.objects.new(name,data);scene.collection.objects.link(camera)
    camera.location=loc;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera=camera;scene.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    items.append({'file':name+'.png','scope':'Isolated actual room and unchanged structural interfaces; Workbench material display, no cast shadows.','width':1000,'height':760})
    print('V4_INTERIOR_DIAGNOSTIC_RENDERED '+name,flush=True)
(out/'interior_diagnostic_views.json').write_text(json.dumps({'source':'Interior_Refinement_Diagnostic.blend','master_overwritten':False,'items':items},ensure_ascii=False,indent=2),encoding='utf8')
