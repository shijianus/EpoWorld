"""Render and export assets from the preserved V2 checkpoint in Blender 5.3."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--historical-scripts', required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    sys.path.insert(0, str(args.historical_scripts.resolve()))
    import finalize_export

    checkpoint = Path(bpy.data.filepath).resolve()
    root = checkpoint.parent.parent
    source = bpy.context.scene
    original_camera = source.camera.name
    version = list(bpy.data.version)
    source.frame_set(1)
    source.camera = bpy.data.objects['Overview']
    source.render.engine = 'BLENDER_WORKBENCH'
    source.render.resolution_x = 1280
    source.render.resolution_y = 720
    source.render.resolution_percentage = 100
    source.render.image_settings.file_format = 'PNG'
    source.render.use_compositing = False
    source.display.shading.light = 'STUDIO'
    source.display.shading.color_type = 'MATERIAL'
    source.display.shading.show_shadows = True
    source.display.shading.show_cavity = True
    source.display.shading.cavity_type = 'BOTH'
    source.display.shading.background_type = 'WORLD'
    preview = root / 'previews/01_V2_Checkpoint_Overview.png'
    preview.parent.mkdir(exist_ok=True)
    source.render.filepath = str(preview)
    bpy.ops.render.render(write_still=True)

    finalize_export.CORE_COLLECTIONS += ('PROPS_V2',)
    export_scene, objects, statistics = finalize_export.make_export_scene(source)
    bpy.context.window.scene = export_scene
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    model = root / 'exports/SkyTree_Base.glb'
    model.parent.mkdir(exist_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(model), export_format='GLB', use_selection=True, use_active_scene=True,
        export_animations=False, export_cameras=False, export_lights=False, export_yup=True,
        export_materials='EXPORT', export_gpu_instances=False,
    )
    if 'FINISHED' not in result:
        raise RuntimeError(f'V2 recovery export failed: {result}')

    model_bytes = model.read_bytes()
    model_hash = hashlib.sha256(model_bytes).hexdigest()
    template = (root / 'viewer/viewer_template.html').read_text(encoding='utf-8')
    substitutions = {
        '__SKYTREE_GLB_SIZE__': str(len(model_bytes)),
        '__SKYTREE_GLB_SHA256__': model_hash,
        '__SKYTREE_GLB_BASE64__': base64.b64encode(model_bytes).decode('ascii'),
    }
    for marker, value in substitutions.items():
        if template.count(marker) != 1:
            raise ValueError(f'Unexpected number of occurrences of {marker}')
        template = template.replace(marker, value)
    (root / 'SkyTree_Local_Viewer.html').write_text(template, encoding='utf-8')
    (root / 'recovery_report.json').write_text(json.dumps({
        'source': str(checkpoint.relative_to(root).as_posix()),
        'source_sha256': hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        'saved_blend_format': version,
        'default_camera': original_camera,
        'blender_recovery_version': bpy.app.version_string,
        'preview': {'path': preview.relative_to(root).as_posix(), 'camera': 'Overview', 'frame': 1,
                    'width': 1280, 'height': 720, 'engine': 'BLENDER_WORKBENCH'},
        'export': {'path': model.relative_to(root).as_posix(), 'frame': 1, 'size_bytes': len(model_bytes),
                   'sha256': model_hash, **statistics},
        'viewer': 'Recovered V2 template with the newly exported checkpoint GLB',
    }, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
