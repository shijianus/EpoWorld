"""Read the one near-door window joint in the independent V4 diagnostic copy."""
import bpy,json,importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('v4_int',root/'scripts/v4/refine_interior.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
names=['V4_Entry_Interior_Casing','V3_Entry_Solid_Arch_Reveal']
for i in range(4):names += ['V4_Window_%02d_Fitted_Casing'%i,'V3_Window_%d_Continuous_Reveal'%i]
surfaces=m._collect([bpy.data.objects[n] for n in names])
report={'source':bpy.data.filepath,'pairs':m._crossings(surfaces,names[:2],names[2:]),'master_saved':False}
(root/'reports/v4/entry_window_joint_before_fix.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('ENTRY_WINDOW_PAIRS '+json.dumps(report['pairs']),flush=True)
