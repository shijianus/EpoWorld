"""Produce two neutral, roof-off layout views during the requested V3 repair.

These are diagnostic views of the actual current furniture geometry, with
unrelated exterior/roof objects omitted for visibility.  No .blend is saved.
Usage: blender -b SkyTree_Master.blend -P scripts/v3/render_interior_layout_diagnostic.py
"""
import importlib.util
from pathlib import Path
import bpy

root = Path(bpy.data.filepath).resolve().parent
spec = importlib.util.spec_from_file_location("v3_interior_repair", root / "scripts" / "v3" / "repair_interior_layout.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
scene = bpy.context.scene
scene.frame_set(1)
output = root / "reports" / "v3"
output.mkdir(parents=True, exist_ok=True)

# Complete room data is measured before any render-only cutaway hiding.
before_report = module.diagnose(bpy)
hide_state = {obj.name: obj.hide_render for obj in scene.objects}
interior = bpy.data.collections["INTERIOR"]
interior_names = {obj.name for obj in interior.all_objects}

def cutaway_visibility():
    for obj in scene.objects:
        obj.hide_render = (obj.name not in interior_names or
                           obj.name.startswith(("Interior_Ceiling", "Ceiling_Rafter_", "Pendant_")))
        if obj.type in {"MESH", "CURVE"}:
            obj.color = (0.53, 0.55, 0.53, 1.0) if obj.name.startswith(("Floor_", "Interior_", "Entry_")) else (0.79, 0.79, 0.76, 1.0)

camera_data = bpy.data.cameras.new("DIAGNOSTIC_Interior_Ortho")
camera_data.type = "ORTHO"
camera_data.ortho_scale = 9.4
camera = bpy.data.objects.new("DIAGNOSTIC_Interior_Ortho", camera_data)
scene.collection.objects.link(camera)
camera.location = (0, -0.50, 15)
camera.rotation_euler = (0, 0, 0)
scene.camera = camera
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x = 1000
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "OBJECT"
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = "BOTH"
scene.display.shading.curvature_ridge_factor = 1.0
scene.display.shading.curvature_valley_factor = 1.0
scene.display.shading.background_type = "WORLD"
scene.world.color = (0.19, 0.20, 0.19)
scene.display.render_aa = "16"
scene.use_nodes = False
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1

cutaway_visibility()
scene.render.filepath = str(output / "interior_before_layout_neutral.png")
bpy.ops.render.render(write_still=True)
for obj in scene.objects:
    if obj.name in hide_state:
        obj.hide_render = hide_state[obj.name]
result = module.apply(bpy)
# Newly created feet belong to the same current INTERIOR collection.
interior_names = {obj.name for obj in interior.all_objects}
cutaway_visibility()
scene.render.filepath = str(output / "interior_after_layout_neutral.png")
bpy.ops.render.render(write_still=True)
print("V3_INTERIOR_DIAGNOSTIC_IMAGES " + str(output), flush=True)
print("No Master saved; exterior/roof omissions are diagnostic display settings only.", flush=True)
