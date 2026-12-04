"""Optional explicit preset helper; the saved file already works without running it.
blender -b SkyTree_Master.blend -P scripts/apply_preset.py -- Winter_Snow /absolute/path/Winter_Copy.blend
"""
import bpy,json,sys
from pathlib import Path
root=Path(bpy.data.filepath).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Film_Base']
content=json.loads((root/'presets.json').read_text(encoding='utf8'));presets=content['presets'] if isinstance(content,dict) else content
entry=next(p for p in presets if p['name']==args[0])
bpy.context.scene.frame_set(entry['frame'])
print('PRESET_APPLIED',entry['name'],entry['frame'])
if len(args)>1:bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[1]).resolve()),compress=True)
