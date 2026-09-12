import bpy,json,sys
from pathlib import Path
ROOT=Path(r'G:/Repositories/AgeOfMax')
rows={}
for unit in ['knight','cavalry','dino-rider']:
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/f'art/blender/unit-{unit}.blend'),load_ui=False)
 s=bpy.context.scene;s.frame_set(1)
 rows[unit]={'objects':[{'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'loc':list(o.location),'groups':list(o.vertex_groups.keys()) if o.type=='MESH' else None,'dimensions':list(o.dimensions)} for o in bpy.data.objects if o.type not in ['LIGHT','CAMERA']], 'bones':[{ 'name':b.name,'head':list(b.head_local),'tail':list(b.tail_local),'parent':b.parent.name if b.parent else None} for o in bpy.data.objects if o.type=='ARMATURE' for b in o.data.bones], 'scene':{k:str(s[k]) for k in s.keys()},'camera':list(s.camera.location)}
out=ROOT/'art/blender/candidates/animation-v3/mounted-family';out.mkdir(parents=True,exist_ok=True)
(out/'anatomy.json').write_text(json.dumps(rows,indent=2))
print('MOUNTED_ANATOMY_READY')
