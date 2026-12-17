"""Read actual saved reaction poses and report geometry, camera and articulation."""
import argparse,hashlib,json,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT));import build_reactions as BUILD
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def quant(matrix):return tuple(round(float(x),5) for row in matrix for x in row)
def transforms():
 result={o.name:quant(o.matrix_world) for o in bpy.data.objects if o.type in ['MESH','CURVE']}
 for rig in [o for o in bpy.data.objects if o.type=='ARMATURE']:
  result.update({rig.name+'/'+b.name:quant(b.matrix) for b in rig.pose.bones})
 return result
def geometry_bounds(body):
 scene=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();xs=[];ys=[];zs=[];body_x=[];minimum=(1e9,None)
 origin=world_to_camera_view(scene,scene.camera,Vector((0,0,0)))
 axes=[world_to_camera_view(scene,scene.camera,Vector(axis)) for axis in [(1,0,0),(0,1,0),(0,0,1)]]
 cx=np.array([v.x-origin.x for v in axes]);cy=np.array([v.y-origin.y for v in axes])
 found=set()
 for obj in bpy.data.objects:
  if obj.type not in ['MESH','CURVE'] or obj.hide_render:continue
  e=obj.evaluated_get(dg);mesh=e.to_mesh()
  try:
   if not len(mesh.vertices):continue
   vertices=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',vertices)
   matrix=np.array(e.matrix_world);world=vertices.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
   px=(world@cx+origin.x)*256;py=(1-(world@cy+origin.y))*256
   xs.extend([float(px.min()),float(px.max())]);ys.extend([float(py.min()),float(py.max())]);low=float(world[:,2].min());zs.append(low)
   if low<minimum[0]:minimum=(low,obj.name)
   if obj.name in body['selectedMeshes']:
    body_x.extend([float(px.min()),float(px.max())]);found.add(obj.name)
  finally:e.to_mesh_clear()
 assert found==set(body['selectedMeshes']),'Body mesh selection differs'
 return {'projectedBounds':[min(xs),min(ys),max(xs),max(ys)],'worldMinimumZ':min(zs),'lowestObject':minimum[1],
   'body':{'minX':min(body_x),'maxX':max(body_x),'rear':max(0,128-min(body_x))*body['scale'],'front':max(0,max(body_x)-128)*body['scale']}}
parser=argparse.ArgumentParser();parser.add_argument('--units',default='clubman,knight,mech,tank');parser.add_argument('--factions',choices=['player','both'],default='player');parser.add_argument('--report',default='source-audit.json');args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
records={};errors=[]
body_path=ROOT/"art/qa/melee-body-fix-20260912/body-projection.json";body_report=json.loads(body_path.read_text())
for uid in args.units.split(','):
 for suffix in ['','-enemy'] if args.factions=='both' else ['']:
  key=uid+suffix;source=OUT/'sources'/f'unit-{key}.blend';baseline=OUT/'baseline'/source.name
  canonical=ROOT/'art/blender'/source.name
  before=sha(source);body=body_report['rows'][key]
  assert body['sourceSha256']==sha(baseline)
  bpy.ops.wm.open_mainfile(filepath=str(baseline),load_ui=False);bpy.context.view_layer.update();original_geometry=BUILD.geometry()
  camera=bpy.context.scene.camera;camera_data={'location':list(camera.location),'rotation':list(camera.rotation_euler),'ortho':camera.data.ortho_scale}
  original_actions=json.loads(bpy.context.scene['animation_study_actions'])
  bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;clips=json.loads(scene['reaction_actions'])
  assert BUILD.geometry()==original_geometry and sha(canonical)==sha(baseline)
  camera=scene.camera;actual_camera={'location':list(camera.location),'rotation':list(camera.rotation_euler),'ortho':camera.data.ortho_scale}
  assert camera_data==actual_camera and original_actions==json.loads(scene['animation_study_actions'])
  record={'sourceSha256':before,'canonicalSha256':sha(canonical),'geometryBindingsPreserved':True,'cameraPreserved':True,'originalActionBindingsPreserved':True,'clips':{}}
  for clip,count in [('hit',4),('death',8)]:
   for name,action in clips[clip].items():bpy.data.objects[name].animation_data.action=bpy.data.actions[action]
   samples=[]
   for frame in range(count):
    scene.frame_set(frame);bpy.context.view_layer.update()
    samples.append({'frame':frame,'geometry':geometry_bounds(body),'transforms':transforms()})
   for sample in samples:
    bounds=sample['geometry']
    if bounds['worldMinimumZ'] < -.01:errors.append(key+'/'+clip+'/'+str(sample['frame'])+': below ground '+str(bounds['worldMinimumZ'])+' '+bounds['lowestObject'])
    if clip=='hit':
     for side in ['rear','front']:
      if bounds['body'][side] > body['recommended'][side]+.001:errors.append(key+'/hit/'+str(sample['frame'])+': body '+side+' exceeds existing profile by '+str(bounds['body'][side]-body['recommended'][side]))
   first=samples[0]['transforms'];last=samples[-1]['transforms']
   changed=[name for name in first if first[name]!=last[name]]
   if len(changed)<4:errors.append(key+'/'+clip+': insufficient independent articulated transforms')
   record['clips'][clip]={'frames':[{'frame':f['frame'],**f['geometry']} for f in samples],'changedTransformCount':len(changed),'changedTransforms':changed}
  assert sha(source)==before
  records[key]=record
  print('REACTION_AUDIT',key,'lowest',min(v['worldMinimumZ'] for c in record['clips'].values() for v in c['frames']),flush=True)
report={'version':1,'bodySelectionReport':{'file':str(body_path),'sha256':sha(body_path)},'groundTolerance':.01,'status':'source_audit_not_visual_acceptance','passed':not errors,'sources':records,'errors':errors}
(OUT/args.report).write_text(json.dumps(report,indent=2))

if errors:raise RuntimeError('Reaction physical validation failed: '+repr(errors))
