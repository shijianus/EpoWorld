"""Render four neutral orthographic presentations of the actual final V7 model.

Run serially after the release media queue:
    blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 \
        -P scripts/v7/produce_structure_views.py -- --threads 8

Outputs: previews_v7/structure_Front.png, structure_Back.png,
structure_Side.png and structure_Top.png, each 1280 x 960, base frame 1.

These are new production images of the completed final model. Temporary
orthographic cameras and Workbench SINGLE grey shading are created only in
this rendering process. They are not earlier blockout checkpoints, acceptance
checks, collision tests or physical-lighting renders. The Master and its
native_scene_v7.json are never saved or modified by this script.

Production.record/update_report provide the same actual source hashes,
completed-file records, timing and memory fields as the release media jobs.
"""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/v7'))
from produce_media import Production


RECIPE = 'V7_Final_Model_Neutral_Orthographic_A'
GREY = (.6, .6, .6)
WIDTH, HEIGHT, SAMPLES = 1280, 960, 8
VIEWS = {
    'front': {
        'filename': 'structure_Front',
        'label': '最終模型中性灰正視圖：入口朝向',
        'position': (0., -95., 17.), 'target': (0., 0., 17.),
        'ortho_scale': 60., 'view_direction': 'toward +Y; entrance faces viewer',
    },
    'back': {
        'filename': 'structure_Back',
        'label': '最終模型中性灰背視圖',
        'position': (0., 95., 17.), 'target': (0., 0., 17.),
        'ortho_scale': 60., 'view_direction': 'toward -Y',
    },
    'side': {
        'filename': 'structure_Side',
        'label': '最終模型中性灰側視圖：從 +X 看向主幹',
        'position': (95., 0., 17.), 'target': (0., 0., 17.),
        'ortho_scale': 60., 'view_direction': 'toward -X',
    },
    'top': {
        'filename': 'structure_Top',
        'label': '最終模型中性灰俯視圖：樹冠、院落與環路',
        'position': (0., 0., 150.), 'target': (0., 0., 0.),
        'ortho_scale': 90., 'view_direction': 'toward -Z; world +Y up in image',
    },
}


class NeutralProduction(Production):
    def setup(self, width, height, samples, engine=None):
        super().setup(width, height, samples, 'BLENDER_WORKBENCH')
        shading = self.scene.display.shading
        shading.color_type = 'SINGLE'
        shading.single_color = GREY
        shading.background_color = (.12, .12, .12)
        # The inherited studio/cavity presentation makes actual closed geometry
        # legible; environment, lamps and compositor stay outside this render.

    def signature(self, settings):
        return super().signature({
            **settings, 'neutral_recipe': RECIPE, 'single_color': list(GREY),
            'orthographic_view_definitions': VIEWS,
        })

    def record(self, path, item):
        item['pipeline'] = 'workbench-single-neutral-orthographic-final-geometry'
        item['neutral_geometry_preview'] = True
        item['physical_environment_lighting'] = False
        item['temporary_camera_persisted_in_master'] = False
        item['master_modified_or_resaved'] = False
        item['native_report_modified'] = False
        item['production_scope'] = (
            'Actual final V7 geometry presented with temporary orthographic '
            'cameras and single neutral-grey Workbench shading. This is media '
            'production, not a prior blockout, acceptance or collision check.'
        )
        super().record(path, item)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--view', choices=['all', *VIEWS], default='all')
    parser.add_argument('--threads', type=int, default=8)
    parser.add_argument('--force', action='store_true')
    parser.set_defaults(job='structure_views', engine='BLENDER_WORKBENCH', denoise=False)
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    return parser.parse_args(argv)


def main():
    import bpy
    from mathutils import Vector

    args = arguments()
    production = NeutralProduction(bpy, args)
    temporary_objects = []
    temporary_collection = None
    try:
        temporary_collection = bpy.data.collections.new('V7_Temporary_Production_Ortho_Cameras')
        production.scene.collection.children.link(temporary_collection)
        selected = VIEWS if args.view == 'all' else [args.view]
        for key in selected:
            view = VIEWS[key]
            camera_data = bpy.data.cameras.new('V7_Temporary_Structure_' + key.title())
            camera_data.type = 'ORTHO'
            camera_data.ortho_scale = view['ortho_scale']
            camera_data.clip_start = .1
            camera_data.clip_end = 650.
            camera = bpy.data.objects.new(camera_data.name, camera_data)
            temporary_collection.objects.link(camera)
            temporary_objects.append(camera)
            camera.location = view['position']
            camera.rotation_euler = (Vector(view['target']) - camera.location).to_track_quat('-Z', 'Y').to_euler()
            production.still(
                view['filename'], camera.name, 1, WIDTH, HEIGHT, SAMPLES,
                view['label'], kind='structure', main_delivery_key=False,
                neutral_geometry_preview=True, physical_environment_lighting=False,
                geometry_state='Final V7 Master / Film_Base / frame 1',
                neutral_color_rgb=list(GREY), temporary_orthographic_camera=True,
                camera_definition={
                    'type': 'ORTHO', 'position_blender_xyz_m': list(view['position']),
                    'target_blender_xyz_m': list(view['target']),
                    'orthographic_scale_m': view['ortho_scale'],
                    'view_direction': view['view_direction'],
                },
            )
        production.close('complete')
    except BaseException as error:
        production.close('failed', error)
        raise
    finally:
        # The saved camera is restored by Production.close before temporary
        # process-local cameras are discarded. No bpy.ops.wm.save_* is used.
        for camera in temporary_objects:
            data = camera.data
            bpy.data.objects.remove(camera, do_unlink=True)
            if data.users == 0:
                bpy.data.cameras.remove(data)
        if temporary_collection is not None:
            bpy.data.collections.remove(temporary_collection)


if __name__ == '__main__':
    main()
