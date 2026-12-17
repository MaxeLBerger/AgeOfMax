"""Author articulated reaction clips in independent saved Blender copies."""
import argparse,hashlib,json,math,shutil,sys,time
from pathlib import Path
import bpy
from mathutils import Matrix,Quaternion,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools/blender'))
import export_scenes as EXPORT
import build_animation_study as POSE
DEFINITIONS={u['id']:u for u in json.loads((ROOT/'data/units.json').read_text())}
# Dedicated grip articulation folds long implements alongside the fallen torso.
GRIP_DEATH={uid:(.12,.12,2.0,.05) for uid in ['musketeer','rifleman','sniper','laser-soldier','plasma-trooper']}
GRIP_DEATH.update({'archer':(.15,1.55,1.8,.10),'duelist':(.25,.10,1.6,.05),'super-heavy':(-.60,0,1.70,.08)})

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def geometry():
 out={}
 for obj in bpy.data.objects:
  if obj.type=='MESH':
   raw={'v':[list(v.co) for v in obj.data.vertices],'f':[(list(p.vertices),p.material_index) for p in obj.data.polygons],
        'materials':[m.name for m in obj.data.materials],'groups':list(obj.vertex_groups.keys()),
        'weights':[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices]}
   out[obj.name]=hashlib.sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest()
 return out
def turn(pivot,axis,angle):
 return Matrix.Translation(pivot)@Quaternion(axis,angle).to_matrix().to_4x4()@Matrix.Translation(-Vector(pivot))
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def interpolate(values,t):
 pos=max(0,min(len(values)-1,t*(len(values)-1)));i=min(len(values)-2,int(pos));u=smooth(pos-i)
 return values[i]*(1-u)+values[i+1]*u
def restore(setup):
 for name,matrix in setup['basis'].items():
  if bpy.data.objects[name].type not in ['CAMERA','LIGHT']:bpy.data.objects[name].matrix_basis=matrix.copy()
 if setup['rig']:
  for name,matrix in setup['boneBasis'].items():setup['rig'].pose.bones[name].matrix_basis=matrix.copy()
 bpy.context.view_layer.update()
def capture(uid):
 scene=bpy.context.scene;actions=EXPORT.authored_animation_actions(scene);EXPORT.set_authored_animation_sample(actions,0)
 rig=next((o for o in bpy.data.objects if o.type=='ARMATURE'),None)
 setup={'uid':uid,'rig':rig,'basis':{o.name:o.matrix_basis.copy() for o in bpy.data.objects},
    'world':{o.name:o.matrix_world.copy() for o in bpy.data.objects},'originalActions':actions,
    'boneBasis':{p.name:p.matrix_basis.copy() for p in rig.pose.bones} if rig else {},
    'pose':{p.name:p.matrix.copy() for p in rig.pose.bones} if rig else {},
    'legs':[]}
 for obj in bpy.data.objects:
  if obj.animation_data and obj.animation_data.action:obj.animation_data.action.use_fake_user=True
  obj.animation_data_clear()
  if obj.type=='MESH' and obj.data.shape_keys and obj.data.shape_keys.animation_data:
   keys=obj.data.shape_keys
   if keys.animation_data.action:keys.animation_data.action.use_fake_user=True
   keys.animation_data_clear()
 mounted=uid in ['knight','cavalry','dino-rider']
 if mounted:
  setup['body']=bpy.data.objects['Mounted study / body and saddle']
  for i in range(4):
   suffix=f'.{i:03d}' if i else ''
   names=[n+suffix for n in ['Upper mount leg','Lower mount leg','Mount knee']]
   if uid=='dino-rider':names += ['Three clawed toes'+(f'.{j:03d}' if j else '') for j in range(i*3,i*3+3)]
   else:names += ['Cloven hoof'+suffix]
   objects=[bpy.data.objects[name] for name in names]
   feet=[o for o in objects if o.name.startswith(('Cloven hoof','Three clawed toes'))]
   assert len(feet)==(3 if uid=='dino-rider' else 1),(uid,i,[o.name for o in objects])
   knee=setup['world']['Mount knee'+suffix].translation.copy()
   foot=sum((setup['world'][o.name].translation for o in feet),Vector())/len(feet)
   holder=bpy.data.objects['Articulated mount leg'+suffix]
   local=holder.location.copy()
   if uid=='dino-rider':
    if i<2:local.x+=.3
   hip=setup['world'][setup['body'].name]@local
   setup['legs'].append({'i':i,'hip':hip,'knee':knee,'foot':foot,'objects':objects,'feet':feet,
                        'bearing':uid!='dino-rider' or i<2,'l1':(knee-hip).length,'l2':(foot-knee).length})
 if uid=='mech':
  for suffix in ['', '.001']:
   names={n:bpy.data.objects[n+suffix] for n in ['Hip joint','Upper mechanical leg','Exposed knee bearing','Shin armour','Armoured stabilizer foot','Foot toe edge','Leg piston']}
   hip=setup['world'][names['Hip joint'].name].translation.copy()
   knee=setup['world'][names['Exposed knee bearing'].name].translation.copy()
   foot=setup['world'][names['Armoured stabilizer foot'].name].translation.copy()
   piston=names['Leg piston'];vertices=piston.data.vertices
   ends=[setup['world'][piston.name]@Vector((0,0,min(v.co.z for v in vertices))),setup['world'][piston.name]@Vector((0,0,max(v.co.z for v in vertices)))]
   ends.sort(key=lambda p:-p.z)
   setup['legs'].append({'hip':hip,'knee':knee,'foot':foot,'names':names,'l1':(knee-hip).length,'l2':(foot-knee).length,'pistonEnds':ends})
 return setup
def rig_pose(setup,clip,t):
 rig=setup['rig'];POSE.RIG=rig;matrices=setup['pose'];mounted=setup['uid'] in ['knight','cavalry','dino-rider']
 hit=interpolate([.35,1,.55,.12,0],t) if clip=='hit' else 0
 fall=smooth(t) if clip=='death' else 0
 height=(matrices['spine'].translation-matrices['root'].translation).z
 drop=-(.04*hit+(.09 if mounted else .28 if setup['uid']=='super-heavy' else .38 if setup['uid']=='swordsman' else .50 if setup['uid']=='duelist' else .48 if setup['uid'] in ['sniper','laser-soldier','plasma-trooper'] else .54)*fall)
 recoil=interpolate([0,-.13,-.1,.12,.55,1.10,1.22,1.20],t) if clip=='death' else -(.08 if setup['uid'] in ['grenadier','plasma-trooper'] else .10)*hit
 if setup['uid']=='super-heavy' and clip=='death':recoil*=.82
 shift=Matrix.Translation(Vector((-.015*hit-.10*fall,0,drop)))
 upper=shift@turn(matrices['spine'].translation,(0,1,0),recoil)
 desired={}
 for bone in rig.pose.bones:
  name=bone.name
  if name=='root':delta=shift
  elif name.startswith(('thigh.','shin.','foot.')):delta=shift
  else:delta=upper
  if name.startswith(('weapon.','mounted.','shield.','bow.','sling.','grenade.','hand.')):
   if clip=='death' and (mounted or setup['uid'] in GRIP_DEATH):
    grip=matrices['hand.near'].translation
    target=upper@grip
    cap,roll,yaw,_=GRIP_DEATH.get(setup['uid'],(.42,0,0,.02))
    rotation=Quaternion((0,0,1),yaw*fall)@Quaternion((1,0,0),roll*fall)@Quaternion((0,1,0),min(recoil,cap) if cap>=0 else cap*fall)
    delta=Matrix.Translation(target)@rotation.to_matrix().to_4x4()@Matrix.Translation(-grip)
   lift=GRIP_DEATH[setup['uid']][3] if setup['uid'] in GRIP_DEATH else {'spearman':.21,'slinger':.13,'swordsman':.18}.get(setup['uid'],.02)
   delta=Matrix.Translation(Vector((-.025*hit,0,.05*hit+lift*fall)))@delta
  desired[name]=delta@matrices[name]
 for name,matrix in desired.items():
  rig.pose.bones[name].matrix=matrix
  bpy.context.view_layer.update()
 # Head independently protects the neck then hangs; it is not a rigid root fall.
 head_pivot=desired['head'].translation
 rig.pose.bones['head'].matrix=turn(head_pivot,(0,1,0),.08*hit+.18*fall)@desired['head']
 bpy.context.view_layer.update()
 if not mounted:
  for side in ['near','far']:
   foot=matrices['foot.'+side].copy()
   if side=='far' and setup['uid'] in ['super-heavy','swordsman','sniper','laser-soldier','plasma-trooper']:
    toe=foot@Vector((0,rig.data.bones['foot.'+side].length,0));toe.z=.18 if setup['uid']=='super-heavy' else .07
    foot=turn(toe,(0,1,0),.55*fall)@foot
   target=foot.translation.copy();target.x+=(-.10 if side=='far' else .035)*fall
   POSE.solve_leg('thigh.'+side,'shin.'+side,target,(1,0,0))
   foot.translation=target
   rig.pose.bones['foot.'+side].matrix=foot;bpy.context.view_layer.update()
 # Keep the primary grip on its implement, while the support hand may release
 # during collapse. This respects finite arm lengths instead of stretching a rig.
 if clip=='death' and setup['uid'] in GRIP_DEATH:
  rest=rig.data.bones['arm.near'];parent=rig.pose.bones[rest.parent.name]
  head=parent.matrix@parent.bone.matrix_local.inverted()@rest.head_local
  target=desired['hand.near'].translation;reach=target-head
  maximum=(rest.length+rig.data.bones['forearm.near'].length)*.995
  correction=head+reach.normalized()*min(reach.length,maximum)-target
  for name in desired:
   if name.startswith(('weapon.','mounted.','shield.','bow.','sling.','grenade.','hand.')):
    desired[name].translation+=correction
    rig.pose.bones[name].matrix=desired[name];bpy.context.view_layer.update()
  if setup['uid']=='archer':desired['hand.far']=upper@matrices['hand.far']
 for side in ['near','far']:
  name='hand.'+side
  target=desired[name].translation
  if clip=='death' and setup['uid'] in GRIP_DEATH and side=='far':
   rest=rig.data.bones['arm.far'];parent=rig.pose.bones[rest.parent.name]
   head=parent.matrix@parent.bone.matrix_local.inverted()@rest.head_local;reach=target-head
   maximum=(rest.length+rig.data.bones['forearm.far'].length)*.995
   target=head+reach.normalized()*min(reach.length,maximum);desired[name].translation=target
  POSE.solve_leg('arm.'+side,'forearm.'+side,target,(0,-1 if side=='near' else 1,-.25))
  rig.pose.bones[name].matrix=desired[name];bpy.context.view_layer.update()
def mounted_pose(setup,clip,t):
 uid=setup['uid'];hit=interpolate([.35,1,.55,.12,0],t) if clip=='hit' else 0;fall=smooth(t) if clip=='death' else 0
 body=setup['body'];rest=setup['world'];pivot=Vector((0,0,.9))
 delta=Matrix.Translation(Vector((-.045*hit-.06*fall,0,-.065*hit-.40*fall)))@turn(pivot,(0,1,0),-.035*hit+.10*fall)
 body.matrix_world=delta@rest[body.name];bpy.context.view_layer.update()
 for leg in setup['legs']:
  hip=delta@leg['hip'];foot=leg['foot'].copy()
  if leg['bearing']:
   foot.x+=(-.12 if leg['i']%2 else .10)*fall
   knee=POSE.joint(hip,foot,leg['l1'],leg['l2'],(-1,0,0) if uid!='dino-rider' else (1,0,0))
  else:
   foot=delta@foot+Vector((-.08*fall,0,-.015*hit))
   reach=foot-hip
   if reach.length>(leg['l1']+leg['l2'])*.995:foot=hip+reach.normalized()*(leg['l1']+leg['l2'])*.995
   knee=POSE.joint(hip,foot,leg['l1'],leg['l2'],(0,0,-1))
  for obj in leg['objects']:
   if obj.name.startswith('Upper mount leg'):oldstart,start,oldaxis,axis=leg['hip'],hip,leg['knee']-leg['hip'],knee-hip
   elif obj.name.startswith('Lower mount leg'):oldstart,start,oldaxis,axis=leg['knee'],knee,leg['foot']-leg['knee'],foot-knee
   elif obj.name.startswith('Mount knee'):oldstart,start,oldaxis,axis=leg['knee'],knee,Vector((0,0,1)),Vector((0,0,1))
   else:oldstart,start,oldaxis,axis=leg['foot'],foot,Vector((0,0,1)),Vector((0,0,1))
   transform=Matrix.Translation(start)@oldaxis.rotation_difference(axis).to_matrix().to_4x4()@Matrix.Translation(-oldstart)
   obj.matrix_world=transform@rest[obj.name]
 rig_pose(setup,clip,t)
def mech_pose(setup,clip,t):
 hit=interpolate([.35,1,.55,.12,0],t) if clip=='hit' else 0;fall=smooth(t) if clip=='death' else 0
 rest=setup['world'];root=bpy.data.objects['Mechanical motion rig']
 delta=Matrix.Translation(Vector((-.005*hit-.08*fall,0,-.035*hit-.44*fall)))@turn(Vector((0,0,1.1)),(0,1,0),-.025*hit+.60*fall)
 root.matrix_world=delta@rest[root.name];bpy.context.view_layer.update()
 for leg in setup['legs']:
  hip=delta@leg['hip'];foot=leg['foot'].copy();foot.x-=.10*fall
  knee=POSE.joint(hip,foot,leg['l1'],leg['l2'],(-1+.80*fall,(1 if leg['hip'].y>0 else -1)*.85*fall,0))
  for name,obj in leg['names'].items():
   if name in ['Hip joint']:transform=Matrix.Translation(hip-leg['hip'])
   elif name=='Upper mechanical leg':transform=Matrix.Translation(hip)@(leg['knee']-leg['hip']).rotation_difference(knee-hip).to_matrix().to_4x4()@Matrix.Translation(-leg['hip'])
   elif name=='Exposed knee bearing':transform=Matrix.Translation(knee-leg['knee'])
   elif name=='Shin armour':transform=Matrix.Translation(knee)@(leg['foot']-leg['knee']).rotation_difference(foot-knee).to_matrix().to_4x4()@Matrix.Translation(-leg['knee'])
   elif name in ['Armoured stabilizer foot','Foot toe edge']:transform=Matrix.Translation(foot-leg['foot'])
   else:
    old_top,old_bottom=leg['pistonEnds'];old_axis=old_bottom-old_top
    lower_rotation=(leg['foot']-leg['knee']).rotation_difference(foot-knee)
    top=hip+(old_top-leg['hip']);bottom=knee+lower_rotation@(old_bottom-leg['knee'])
    new_axis=bottom-top
    transform=Matrix.Translation((top+bottom)/2)@old_axis.rotation_difference(new_axis).to_matrix().to_4x4()@Matrix.Translation(-(old_top+old_bottom)/2)
   obj.matrix_world=transform@rest[obj.name]
   if name=='Leg piston':obj.scale.z*=new_axis.length/old_axis.length
   if name=='Shin armour':obj.scale.z*=1-.30*fall
 # Independently drop both arm assemblies and bow the command head.
 for suffix,side in [('',-1),('.001',1)]:
  shoulder=rest['Shoulder bearing'+suffix].translation
  arm_delta=delta@turn(shoulder,(0,1,0),.10*hit+.92*fall)
  for obj in bpy.data.objects:
   if obj.name=='Mech upper arm'+suffix or obj.name=='Armoured gauntlet'+suffix or (obj.name.startswith(('Arm emitter','Arm mounted plasma barrel')) and rest[obj.name].translation.y*side>0):
    obj.matrix_world=arm_delta@rest[obj.name]
 head_delta=delta@turn(rest['Mech command head'].translation+Vector((0,0,-.16)),(0,1,0),.10*hit+.45*fall)
 for name in ['Mech command head','Mech visor']:bpy.data.objects[name].matrix_world=head_delta@rest[name]
def vehicle_pose(setup,clip,t):
 uid=setup['uid'];rest=setup['world'];hit=interpolate([.35,1,.55,.12,0],t) if clip=='hit' else 0;fall=smooth(t) if clip=='death' else 0
 root=bpy.data.objects['Mechanical motion rig'];root.matrix_world=rest[root.name];bpy.context.view_layer.update()
 if uid=='tank':
  chassis=Matrix.Translation(Vector((-.02*hit,0,-.035*hit-.12*fall)))@turn(Vector((0,0,.45)),(0,1,0),-.02*hit+.035*fall)
  turret=chassis@turn(Vector((-.05,0,1.23)),(0,0,1),-.10*hit-.38*fall)
  barrel=turret@turn(Vector((.23,0,1.42)),(0,1,0),.09*hit+.40*fall)
  for obj in bpy.data.objects:
   if obj.type not in ['MESH','CURVE'] or obj.hide_render:continue
   name=obj.name
   if name.startswith(('Road wheel','Wheel hub','Animated individual track shoe','Track')):continue
   transform=barrel if name in ['Tank cannon','Muzzle brake','Muzzle bore'] else turret if any(token in name.lower() for token in ['turret','hatch','periscope','cupola']) else chassis
   obj.matrix_world=transform@rest[name]
 elif uid=='cannon':
  base=Matrix.Translation(Vector((-.025*hit,0,-.025*hit-.09*fall)))
  barrel=base@turn(Vector((0,0,.75)),(0,1,0),.08*hit+.42*fall)
  for obj in bpy.data.objects:
   if obj.type not in ['MESH','CURVE'] or obj.hide_render:continue
   if obj.name.startswith(('Gun carriage wheel','Iron wheel rim','Wooden wheel spoke')):continue
   transform=barrel if obj.name.startswith(('Gun barrel','Dark muzzle','Gun reinforcement band')) else base
   obj.matrix_world=transform@rest[obj.name]
 else:
  base=Matrix.Translation(Vector((-.025*hit,0,-.025*hit-.10*fall)))
  bow=base@turn(Vector((0,0,.8)),(1,0,0),.05*hit+.30*fall)
  for obj in bpy.data.objects:
   if obj.type not in ['MESH','CURVE'] or obj.hide_render:continue
   if obj.name.startswith(('Ballista wheel','Wheel iron tyre')):continue
   obj.matrix_world=(bow if obj.name.startswith(('Composite ballista','Ballista bowstring','Ballista sliding','Ballista quarrel','Iron quarrel')) else base)@rest[obj.name]
def pose(setup,clip,t):
 restore(setup)
 uid=setup['uid']
 if uid in ['knight','cavalry','dino-rider']:mounted_pose(setup,clip,t)
 elif uid=='mech':mech_pose(setup,clip,t)
 elif uid in ['tank','ballista','cannon']:vehicle_pose(setup,clip,t)
 else:rig_pose(setup,clip,t)
 bpy.context.view_layer.update()
def build(uid,suffix):
 key=uid+suffix;source=ROOT/'art/blender'/f'unit-{key}.blend';baseline=OUT/'baseline'/source.name
 baseline.parent.mkdir(parents=True,exist_ok=True)
 if not baseline.exists():shutil.copy2(source,baseline)
 assert sha(source)==sha(baseline),'Canonical source changed since reaction baseline'
 before=sha(source);bpy.ops.wm.open_mainfile(filepath=str(baseline),load_ui=False);scene=bpy.context.scene
 mesh_before=geometry();setup=capture(uid)
 camera=[list(row) for row in scene.camera.matrix_world];ortho=scene.camera.data.ortho_scale
 if uid in ['tank','ballista','cannon']:
  animated=[o for o in bpy.data.objects if o.type in ['MESH','CURVE'] and not o.hide_render]
 else:
  animated=[bpy.data.objects[name] for name in setup['originalActions']['walk'] if name!='Weapon muzzle / runtime socket']
 clips={};motion={}
 for clip,count in [('hit',4),('death',8)]:
  clips[clip]={}
  for obj in animated:
   action=bpy.data.actions.new(f'Reaction {key} / {clip} / {obj.name}');action.use_fake_user=True
   obj.animation_data_create();obj.animation_data.action=action;clips[clip][obj.name]=action.name
  # Dense solved joints retain real continuous articulation between export samples.
  POSE.PREVIOUS={}
  for i in range(65):
   t=i/64;pose(setup,clip,t)
   frame=t*(4 if clip=='hit' else 7)
   for obj in animated:POSE.store_keys(obj,frame)
  for obj in animated:
   for curve in obj.animation_data.action.fcurves:
    for point in curve.keyframe_points:point.interpolation='LINEAR'
  motion[clip]={'sampledPoses':65,'exportSamples':count}
 assert geometry()==mesh_before,'Source mesh topology/material bindings changed'
 assert [list(row) for row in scene.camera.matrix_world]==camera and scene.camera.data.ortho_scale==ortho
 assert sha(source)==before
 scene['reaction_revision']=1;scene['reaction_actions']=json.dumps(clips)
 scene['reaction_contract']='12x256; hit0..3x40ms; death4..11x80ms; origin=.5,.92; no gameplay stun'
 scene['reaction_source_sha256']=before;scene['reaction_source_file']=str(source)
 scene.frame_start=0;scene.frame_end=7;scene.render.fps=25
 for name,action in clips['hit'].items():bpy.data.objects[name].animation_data.action=bpy.data.actions[action]
 scene.frame_set(0);bpy.context.view_layer.update()
 destination=OUT/'sources'/f'unit-{key}.blend';destination.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
 record={'unit':uid,'team':'enemy' if suffix else 'player','source':str(source),'baseline':str(baseline),'sourceSha256':before,
  'file':str(destination),'sha256':sha(destination),'geometryPreserved':True,'cameraPreserved':True,'originalActionsRetained':setup['originalActions'],
  'reactionActions':clips,'motion':motion,'mechanism':'separate articulated torso/head/limb or suspension/turret/barrel controls',
  'sourceUnchanged':sha(source)==before}
 (OUT/'sources'/f'{key}.json').write_text(json.dumps(record,indent=2))
 print('REACTION_SOURCE_READY',key,flush=True)
 return record
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--units',default='clubman,knight,mech,tank');parser.add_argument('--factions',choices=['player','both'],default='player')
 args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
 units=args.units.split(',');assert all(uid in DEFINITIONS for uid in units)
 report=[]
 for uid in units:
  for suffix in ['','-enemy'] if args.factions=='both' else ['']:report.append(build(uid,suffix))
 (OUT/'last-source-build.json').write_text(json.dumps({'status':'sources_built_not_visually_accepted','sources':report},indent=2))
if __name__=='__main__':main()
