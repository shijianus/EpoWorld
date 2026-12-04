"""Read actual V5 room geometry as reconstruction input; no save or render."""
import bpy,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
objects=[]
for ob in bpy.data.collections['INTERIOR'].all_objects:
    corners=[ob.matrix_world@Vector(v) for v in ob.bound_box] if ob.type in {'MESH','CURVE'} else []
    objects.append({'name':ob.name,'type':ob.type,'location':list(ob.matrix_world.translation),
      'dimensions':list(ob.dimensions),'parent':ob.parent.name if ob.parent else None,
      'role':ob.get('V4_role'),'materials':[m.name for m in ob.data.materials if m] if hasattr(ob.data,'materials') else [],
      'bounds':[[min(v[i] for v in corners) for i in range(3)],[max(v[i] for v in corners) for i in range(3)]] if corners else None})
out=root/'reports/v7/v5_room_source.json';out.write_text(json.dumps({'source':'checkpoints/00_V5_Original.blend','objects':objects},ensure_ascii=False,indent=2))
print('V7_ROOM_SOURCE',len(objects),str(out),flush=True)
