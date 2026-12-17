"""Reopen mounted baselines/candidates and verify retained mesh data, materials and presentation."""
import json,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_mounted_animation_study as B

def value(v):
 if isinstance(v,(str,int,float,bool)) or v is None:return v
 try:return list(v)
 except TypeError:return str(v)
def material(m):
 return {'diffuse':list(m.diffuse_color),'nodes':[{'name':n.name,'type':n.type,'inputs':{str(i)+':'+s.name:value(s.default_value) for i,s in enumerate(n.inputs) if hasattr(s,'default_value')}} for n in m.node_tree.nodes] if m.use_nodes else [],'links':[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links] if m.use_nodes else []}
def snapshot():
 s=bpy.context.scene;c=s.camera
 used={m for o in bpy.data.objects if o.type=='MESH' for m in o.data.materials if m}
 return {'mesh_data':{o.name:B.topology(o) for o in bpy.data.objects if o.type=='MESH'},'materials':{m.name:material(m) for m in used},'camera':{'matrix':[list(r) for r in c.matrix_world],'type':c.data.type,'ortho_scale':c.data.ortho_scale,'lens':c.data.lens,'shift':[c.data.shift_x,c.data.shift_y]},'lights':{o.name:{'matrix':[list(r) for r in o.matrix_world],'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color)} for o in bpy.data.objects if o.type=='LIGHT'},'resolution':[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage]}
rows={}
for u in B.SPEED:
 for suffix in ['', '-enemy']:
  key=u+suffix;directory=B.STAGE/key;baseline=directory/'baseline'/f'unit-{key}.blend';candidate=directory/f'unit-{key}.blend'
  hashes=[B.digest(p) for p in [baseline,candidate]]
  bpy.ops.wm.open_mainfile(filepath=str(baseline),load_ui=False);before=snapshot();old_bones={b.name:[list(b.head_local),list(b.tail_local),b.parent.name if b.parent else None] for o in bpy.data.objects if o.type=='ARMATURE' for b in o.data.bones}
  bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);after=snapshot();assert before==after,('retained scene data',key,[k for k in before if before[k]!=after[k]])
  rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
  assert all([list(rig.data.bones[n].head_local),list(rig.data.bones[n].tail_local),rig.data.bones[n].parent.name if rig.data.bones[n].parent else None]==v for n,v in old_bones.items())
  actions=json.loads(bpy.context.scene['animation_study_actions']);assert set(actions)=={'walk','attack'} and set(actions['walk'])==set(actions['attack'])
  for clip,mapping in actions.items():
   for name,action in mapping.items():assert bpy.data.objects.get(name) and bpy.data.actions.get(action),(key,clip,name)
  assert [B.digest(p) for p in [baseline,candidate]]==hashes
  model=json.loads((directory/'model-check.json').read_text())
  rows[key]={'passed':True,'preserved_meshes':len(before['mesh_data']),'preserved_used_materials':len(before['materials']),'preserved_original_bones':len(old_bones),'camera_lighting_resolution_unchanged':True,'mesh_data_unchanged':True,'material_nodes_links_unchanged':True,'intentional_weapon_transform_change':model['weapon_extension'],'intentional_mount_anatomy_change':model['anatomy_change'],'action_maps_valid':True,'baseline_sha256':hashes[0],'candidate_sha256':hashes[1]}
B.ART['write_json_atomic'](B.STAGE/'preservation-check.json',rows)
print('MOUNTED_PRESERVATION',json.dumps({k:{n:v[n] for n in ['passed','preserved_meshes','preserved_used_materials','preserved_original_bones']} for k,v in rows.items()}))
