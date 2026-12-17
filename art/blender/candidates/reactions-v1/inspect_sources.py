"""Read-only inspection of current saved sources for separate reaction authoring."""
import bpy, hashlib, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
definitions=json.loads((ROOT/'data/units.json').read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
result={'version':1,'source':'current canonical 16-frame saved scenes','units':{}}
for definition in definitions:
 uid=definition['id'];source=ROOT/'art/blender'/f'unit-{uid}.blend';before=sha(source)
 bpy.ops.wm.open_mainfile(filepath=str(source))
 scene=bpy.context.scene
 actions=json.loads(scene['animation_study_actions'])
 for name,action in actions['walk'].items():bpy.data.objects[name].animation_data.action=bpy.data.actions[action]
 scene.frame_set(0);bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get()
 record={'source':str(source),'sha256':before,'gait':json.loads(scene['animation_study_gait']),
         'camera':{'name':scene.camera.name,'matrix':[list(row) for row in scene.camera.matrix_world],'ortho':scene.camera.data.ortho_scale},
         'render':{'size':[scene.render.resolution_x,scene.render.resolution_y],'transparent':scene.render.film_transparent},
         'actions':actions,'armatures':{},'objects':[]}
 for obj in bpy.data.objects:
  if obj.type=='ARMATURE':
   record['armatures'][obj.name]={'matrix':[list(row) for row in obj.matrix_world],
      'bones':{bone.name:{'head':list(bone.head_local),'tail':list(bone.tail_local),'parent':bone.parent.name if bone.parent else None,
              'poseHead':list(obj.pose.bones[bone.name].head),'poseTail':list(obj.pose.bones[bone.name].tail)} for bone in obj.data.bones}}
  if obj.type in ['MESH','CURVE','EMPTY'] and (obj.name in actions['walk'] or obj.type=='EMPTY'):
   record['objects'].append({'name':obj.name,'type':obj.type,'parent':obj.parent.name if obj.parent else None,
      'location':list(obj.matrix_world.translation),'animated':obj.name in actions['walk'],'children':[c.name for c in obj.children]})
 result['units'][uid]=record
 assert sha(source)==before
 print('REACTION_INSPECT',uid,'armatures',','.join(record['armatures']),'animated',len(actions['walk']),flush=True)
result['sourceHashesUnchanged']=True
(OUT/'source-inspection.json').write_text(json.dumps(result,indent=2))
