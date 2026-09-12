import bpy, json, hashlib
from pathlib import Path
root=Path(r'G:/Repositories/AgeOfMax')
out=root/'art/qa/melee-body-fix-20260912'
rows={}
for p in sorted((root/'art/blender').glob('unit-*.blend')):
 if p.stem.endswith('-enemy'): continue
 bpy.ops.wm.open_mainfile(filepath=str(p))
 rows[p.stem[5:]]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'meshes':[{'name':o.name,'materials':[m.name for m in o.data.materials if m],'groups':[g.name for g in o.vertex_groups]} for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]}
(out/'mesh-inventory.json').write_text(json.dumps(rows,indent=2))
for key,row in rows.items():
 print(key+': '+', '.join(o['name'] for o in row['meshes']),flush=True)
