from pathlib import Path
import argparse
import json
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import MAT, PACKAGE, WORK, collection, lamp
from tree import leaf_volume, shape_tree
from landscape import shape_ground, shape_vegetation
from architecture import shape_house
from cameras import fixed_cameras, tour_camera


GROUP_NAMES = ('REF', 'TREE_STRUCTURE', 'TREE_FOLIAGE', 'TREEHOUSE', 'INTERIOR', 'TERRAIN_PATHS', 'PROPS', 'VEGETATION',
               'ENV_SKY_WEATHER', 'SPECIAL_LIGHTS', 'CAMERAS', 'CONTROLS')
KEYS = ('bark','root_bark','twig','crown_deep','crown_blue','crown_teal','crown_light','meadow','path','furrow_wheat',
        'furrow_green','orchard_dark','orchard_mid','orchard_light','plaster_far','roof_far','roof_far_hi','roof_umber',
        'roof_plum','roof_slate','roof_clay','stone_cream','stone_mid','stone_dark','wood_dark','wood_trim','wood_floor',
        'wood_floor_light','wood_floor_dark','glass_gold','glass_blue','house_wall','fence','door_blue','sofa','sofa_base',
        'sedge','grass','grass_light','vine','brass','iron','cream','rug_ink','rug_trim','linen','book_red','book_blue',
        'book_green','pottery','clay','special_bulb','room_bulb','rain','flake','fallen','moss','wall_inner')


def set_base(scene):
    scene.name = 'Sky Tree | Film 3 Reconstruction'
    scene.render.engine = 'BLENDER_EEVEE'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.eevee.taa_render_samples = 20
    scene.eevee.volumetric_tile_size = '8'
    scene.eevee.volumetric_samples = 24
    scene.eevee.use_raytracing = False
    scene.render.film_transparent = False
    bpy.context.preferences.filepaths.save_version = 0
    for group in GROUP_NAMES:
        collection(group)
    collection('REF').hide_render = True


def set_screen(active):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = active
    for workspace in bpy.data.workspaces:
        for screen in workspace.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D':
                    space = area.spaces.active
                    space.clip_end = 570
                    space.region_3d.view_perspective = 'CAMERA'
                    space.region_3d.view_camera_zoom = 9
                    space.overlay.show_overlays = False
                    space.shading.type = 'MATERIAL'
                    space.shading.use_scene_world = True
                    space.shading.use_scene_lights = True
                    space.shading.use_scene_world_render = True
                    space.shading.use_scene_lights_render = True


def neutral(scene):
    world = bpy.data.worlds.new('Neutral review')
    world.use_nodes = True
    world.node_tree.nodes.get('Background').inputs[0].default_value = (.27, .30, .33, 1)
    world.node_tree.nodes.get('Background').inputs[1].default_value = .53
    scene.world = world
    lamp('Neutral key', 'ENV_SKY_WEATHER', 'SUN', (-30, -33, 52), 2.10, (1, .96, .92), (0, 0, 1), 6).data.angle = .16
    lamp('Neutral fill', 'ENV_SKY_WEATHER', 'AREA', (15, -32, 25), 14000, (.84, .92, 1.0), (0, 0, 11), 18)


def render_neutral(scene, views):
    destination = WORK / 'neutral'
    destination.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x = 768
    scene.render.resolution_y = 432
    scene.eevee.taa_render_samples = 10
    for name in ('Survey_Front', 'Survey_Back', 'Survey_Side', 'Survey_Top', 'FP_Start', 'FP_Entry'):
        scene.camera = views[name]
        scene.render.filepath = str(destination / (name + '.png'))
        bpy.ops.render.render(write_still=True)


def main():
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument('--stage', choices=['block', 'base', 'final'], default='final')
    argument_parser.add_argument('--no-neutral-previews', action='store_true')
    settings = argument_parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    begin = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene = bpy.context.scene
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    set_base(scene)
    for key in KEYS:
        material = bpy.data.materials.new(key)
        MAT[key] = material
        material.diffuse_color = (.48, .45, .40, 1.0)
    if settings.stage != 'block':
        from materials import paint
        paint()
    shape_ground()
    shape_tree()
    leaf_volume()
    sites = shape_house()
    shape_vegetation()
    views = fixed_cameras()
    scene.camera = views['FP_Start']
    WORK.mkdir(exist_ok=True)
    if settings.stage == 'block':
        neutral(scene)
        bpy.ops.wm.save_as_mainfile(filepath=str(WORK / 'SkyTree_01_Blockout.blend'), compress=True)
        if not settings.no_neutral_previews:
            render_neutral(scene, views)
    else:
        from details import embellish
        from environment import assemble, controls
        from scatter import scatter_biome
        controller, evaluated = controls(scene, views['FP_Start'], final=settings.stage == 'final')
        embellish(sites, evaluated)
        scatter_biome(evaluated)
        tour_camera(scene, views['FP_Start'])
        assemble(scene, controller, evaluated)
        if settings.stage == 'final':
            scene.frame_end = 2436
        scene.frame_set(1)
        set_screen(controller)
        bpy.ops.file.pack_all()
        output = PACKAGE / 'SkyTree_Master.blend' if settings.stage == 'final' else WORK / 'SkyTree_02_Day.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print('BUILT', settings.stage, len(scene.objects), 'objects', round(time.perf_counter() - begin, 2), 'sec', flush=True)


if __name__ == '__main__':
    main()
