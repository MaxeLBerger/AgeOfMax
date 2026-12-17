"""Isolated mounted family: four-hoof horse IK and corrected bipedal Dino anatomy.
Original mesh topology, materials, camera and rider rest bones are retained. Weapon
shaft object transforms deliberately lengthen the weapons; tips keep their shape. All curves
and the saddle follow the body; every foot is grounded by real segment solves.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Quaternion,Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_animation_study as BASE
import build_ranged_animation_study as COMMON
ROOT=COMMON.ROOT;ART=COMMON.ART
STAGE=ROOT/'art/blender/candidates/animation-v3/mounted-family'
SPEED={'knight':55,'cavalry':67,'dino-rider':58}
HAND_REST={'near':Vector((.34,-.345,1.15)),'far':Vector((.34,.345,1.15))}
SHIELD_REST=Vector((.20,-.485,1.43))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def topology(obj):
 record={'vertices':[list(v.co) for v in obj.data.vertices],'polygons':[(list(p.vertices),p.material_index) for p in obj.data.polygons],
         'materials':[m.name for m in obj.data.materials]}
 return hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()
def vecsample(values,t):return Vector([COMMON.sample([p[i] for p in values],t) for i in range(3)])
def parent_preserve(obj,parent):
 matrix=obj.matrix_world.copy();obj.parent=parent;obj.matrix_world=matrix
def backup(src,dst):
 if not dst.exists():
  temporary=dst.with_suffix(dst.suffix+'.copying');temporary.write_bytes(src.read_bytes());ART['replace_atomic'](temporary,dst)
 assert digest(src)==digest(dst)
def extend_weapon(unit,rig):
 # Stretch only the shaft along its measured cylinder axis, keeping its rear end.
 # Tips, sockets and bindings translate rigidly; their shape and mesh data stay intact.
 shaft=bpy.data.objects['Carved club handle' if unit=='dino-rider' else 'Long ash spear']
 inverse=rig.matrix_world.inverted();local=inverse@shaft.matrix_world
 axis=local.to_3x3().col[2].normalized()
 if axis.z<0:axis=-axis
 points=[inverse@v for v in BASE.world_vertices(shaft)]
 low=min(p.dot(axis) for p in points);high=max(p.dot(axis) for p in points)
 extension=1.50 if unit!='dino-rider' else 1.90
 factor=(high-low+extension)/(high-low)
 pivot=axis*low;stretch=Matrix.Identity(4)
 for row in range(3):
  for col in range(3):stretch[row][col]+=(factor-1)*axis[row]*axis[col]
 transform=rig.matrix_world@Matrix.Translation(pivot)@stretch@Matrix.Translation(-pivot)@inverse
 names=['Long ash spear','Spear socket','Knapped spearhead'] if unit!='dino-rider' else ['Carved club handle','Club leather binding','Club leather binding.001','Stone warclub head']
 before={name:[list(row) for row in bpy.data.objects[name].matrix_world] for name in names}
 shaft.matrix_world=transform@shaft.matrix_world
 translation=rig.matrix_world.to_3x3()@(axis*extension)
 for name in names[1:]:bpy.data.objects[name].matrix_world=Matrix.Translation(translation)@bpy.data.objects[name].matrix_world
 bpy.context.view_layer.update()
 return axis,{'method':'Actual cylinder axis; shaft stretches from fixed rear endpoint, head/socket/bindings rigidly translated',
  'axis_in_rider_rig':list(axis),'extension_in_rider_rig':extension,'extension_world':translation.length,'original_shaft_length_in_rider_rig':high-low,
  'shaft_longitudinal_scale':factor,'modified_object_transforms':names,'original_world_matrices':before,
  'rest_world_matrices':{name:[list(row) for row in bpy.data.objects[name].matrix_world] for name in names}}

def prepare(unit):
 global LEGS,BODY,TAIL,TAIL_REST,RIDER,GRIP,AXIS,SHIELD,ANIMATED,WEAPON_CHANGE
 scene=bpy.context.scene;rig=BASE.RIG;scene.frame_set(1)
 for obj in bpy.data.objects:
  if obj.animation_data and obj.animation_data.action:obj.animation_data.action.use_fake_user=True
  obj.animation_data_clear()
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 for obj in bpy.data.objects:
  if obj.name.startswith('Articulated mount leg'):obj.rotation_euler=(0,0,0)
 bpy.context.view_layer.update()
 LEGS=[]
 for index in range(4):
  suffix=f'.{index:03d}' if index else ''
  holder=bpy.data.objects['Articulated mount leg'+suffix]
  objects=list(holder.children);hip=holder.location.copy()
  knee=BASE.center(bpy.data.objects['Mount knee'+suffix])
  foot_objects=[o for o in objects if o.name.startswith('Cloven hoof' if unit!='dino-rider' else 'Three clawed toes')]
  foot=sum([BASE.center(o) for o in foot_objects],Vector())/len(foot_objects)
  matrices={o.name:o.matrix_world.copy() for o in objects}
  for obj in objects:parent_preserve(obj,None)
  LEGS.append({'index':index,'hip':hip,'knee':knee,'foot':foot,'objects':objects,'feet':foot_objects,'matrices':matrices,
               'offset':([0,.5,.5,0] if unit!='dino-rider' else [0,.5,0,.5])[index],'bearing':unit!='dino-rider' or index<2})
 BODY=bpy.data.objects.new('Mounted study / body and saddle',None);bpy.context.collection.objects.link(BODY)
 limb_objects={o for leg in LEGS for o in leg['objects']}
 RIDER=bpy.data.objects['Rider saddle assembly']
 for obj in list(bpy.data.objects):
  if obj==BODY or obj in limb_objects:continue
  if obj==RIDER or (obj.type in ['MESH','CURVE'] and obj.parent is None and (obj.type=='CURVE' or not obj.vertex_groups)):
   parent_preserve(obj,BODY)
 TAIL=bpy.data.objects.get('Sculpted tapering reptile tail' if unit=='dino-rider' else 'Flowing horse tail')
 TAIL_REST=TAIL.matrix_basis.copy() if TAIL else None
 for side in ['near','far']:
  rest=rig.data.bones['forearm.'+side].tail_local.copy()
  BASE.bone('hand.'+side,rest,rest+Vector((.15,0,0)),'forearm.'+side)
 GRIP=Vector((.34,-.345,1.15) if unit=='dino-rider' else (.40,-.35,1.31))
 AXIS,WEAPON_CHANGE=extend_weapon(unit,rig)
 BASE.bone('mounted.weapon',GRIP,GRIP+AXIS,'root')
 SHIELD=bool(bpy.data.objects.get('Round hide shield'))
 if SHIELD:BASE.bone('mounted.shield',SHIELD_REST,SHIELD_REST+Vector((0,0,.35)),'root')
 for obj in bpy.data.objects:
  if obj.type!='MESH':continue
  group=None
  if obj.name=='Shaped pelvis':group='root'
  if obj.name in ['Hand','Fingers','Fingers.001','Fingers.002']:group='hand.near'
  if obj.name in ['Hand.001','Fingers.003','Fingers.004','Fingers.005']:group='hand.far'
  if obj.name.startswith(('Carved club handle','Club leather binding','Stone warclub head') if unit=='dino-rider' else ('Long ash spear','Spear socket','Knapped spearhead')):group='mounted.weapon'
  if SHIELD and obj.name.startswith(('Round hide shield','Shield ')):group='mounted.shield'
  if group:ART['set_group'](obj,rig,group)
 scene['runtime_weapon_mesh']='Stone warclub head' if unit=='dino-rider' else 'Knapped spearhead'
 bpy.context.view_layer.update()
 if unit!='dino-rider':
  weapon=bpy.data.objects['Knapped spearhead'];evaluated=weapon.evaluated_get(bpy.context.evaluated_depsgraph_get())
  vertices=[evaluated.matrix_world@v.co for v in evaluated.data.vertices];maximum=max(p.x for p in vertices);minimum=min(p.x for p in vertices)
  scene['runtime_weapon_vertex_indices']=[i for i,p in enumerate(vertices) if p.x>=maximum-max(.008,(maximum-minimum)*.025)]
  scene['runtime_weapon_evaluated_vertex_count']=len(vertices)
 camera=scene.camera;BASE.RIGHT=camera.matrix_world.to_3x3().col[0].copy();BASE.RIGHT.z=0;BASE.RIGHT.normalize()
 projection=world_to_camera_view(scene,camera,BASE.RIGHT)-world_to_camera_view(scene,camera,Vector())
 BASE.CYCLE_DISTANCE=SPEED[unit]*.520/(projection.x*256*.51)
 ANIMATED=[BODY,rig,bpy.data.objects['Weapon muzzle / runtime socket']]+[o for leg in LEGS for o in leg['objects']]+([TAIL] if TAIL else [])
def leg_pose(leg,hip,knee,foot,scale=1):
 oldhip=leg['hip'];oldknee=leg['knee'];oldfoot=leg['foot']
 for obj in leg['objects']:
  if obj.name.startswith('Upper mount leg'):
   rotation=(oldknee-oldhip).rotation_difference(knee-hip);start,oldstart=hip,oldhip
  elif obj.name.startswith('Lower mount leg'):
   rotation=(oldfoot-oldknee).rotation_difference(foot-knee);start,oldstart=knee,oldknee
  elif obj.name.startswith('Mount knee'):
   rotation=Quaternion();start,oldstart=knee,oldknee
  else:rotation=Quaternion();start,oldstart=foot,oldfoot
  obj.matrix_world=Matrix.Translation(start)@rotation.to_matrix().to_4x4()@Matrix.Scale(scale,4)@Matrix.Translation(-oldstart)@leg['matrices'][obj.name]
def hand_pose(side,desired,rotation):
 rig=BASE.RIG;rest=rig.data.bones['hand.'+side]
 target=Vector(desired)-rotation@(HAND_REST[side]-rest.head_local)
 BASE.solve_leg('arm.'+side,'forearm.'+side,target,(0,-1 if side=='near' else 1,-.3))
 BASE.set_pose('hand.'+side,target,rotation)
def pose(unit,clip,t):
 rig=BASE.RIG
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 wave=math.sin(math.pi*t)**2 if clip=='attack' else 0
 drop=-.115+.015*math.cos(math.tau*t*2) if clip=='walk' else -.100-.018*wave
 BODY.location=(.025*wave,0,drop);BODY.rotation_mode='QUATERNION';BODY.rotation_quaternion=Quaternion((0,1,0),-.008*wave)
 bpy.context.view_layer.update()
 for leg in LEGS:
  base=leg['foot'].copy();base.x=leg['hip'].x+.04
  hip_local=leg['hip'].copy()
  if unit=='dino-rider' and leg['bearing']:
   hip_local.x+=.30;base.x+=.30
  hip=BODY.matrix_world@hip_local
  if leg['bearing']:
   target,_=BASE.step(t if clip=='walk' else 0,leg['offset'],base,'knight')
   knee=BASE.joint(hip,target,(leg['knee']-leg['hip']).length,(leg['foot']-leg['knee']).length,(-1,0,0) if unit!='dino-rider' else (1,0,0))
   leg_pose(leg,hip,knee,target)
  else:
   # Original duplicate front legs become genuinely smaller raised forelimbs.
   scale=.48;local=Vector((.79,leg['hip'].y,1.03)) + Vector((.02*math.sin(math.tau*t+leg['offset']*math.tau) if clip=='walk' else .045*wave,0,.025*wave))
   target=BODY.matrix_world@local
   knee=BASE.joint(hip,target,(leg['knee']-leg['hip']).length*scale,(leg['foot']-leg['knee']).length*scale,(0,0,-1))
   leg_pose(leg,hip,knee,target,scale)
 if TAIL:
  TAIL.matrix_basis=TAIL_REST.copy()
  pivot=Vector((-.8,0,1.14));sway=.035*math.sin(math.tau*t) if clip=='walk' else -.045*wave
  TAIL.matrix_basis=Matrix.Translation(pivot)@Quaternion((0,0,1),sway).to_matrix().to_4x4()@Matrix.Translation(-pivot)@TAIL_REST
 BASE.set_pose('root',rig.data.bones['root'].head_local)
 lean=.03+.11*wave if unit=='dino-rider' else .025+.08*wave
 BASE.set_pose('spine',rig.data.bones['spine'].head_local,Quaternion((0,1,0),lean))
 spine=rig.pose.bones['spine'];BASE.set_pose('head',spine.matrix@spine.bone.matrix_local.inverted()@rig.data.bones['head'].head_local,Quaternion((0,1,0),.02+.015*wave))
 if unit=='dino-rider':
  hands=[[.36,-.35,1.37],[.16,-.36,1.62],[.01,-.36,1.86],[.22,-.36,1.76],[.63,-.36,1.52],[.60,-.36,1.23],[.40,-.36,1.24],[.35,-.35,1.31],[.36,-.35,1.37]]
  pitches=[1.2,1.65,2.1,1.1,-.14,-.42,.18,.72,1.2]
 else:
  hands=[[.34,-.35,1.41],[.24,-.35,1.44],[.12,-.35,1.49],[.32,-.35,1.57],[.66,-.35,1.63],[.53,-.35,1.58],[.37,-.35,1.49],[.33,-.35,1.43],[.34,-.35,1.41]]
  pitches=[.50,.33,.14,.045,-.025,.065,.20,.37,.50]
  if unit=='cavalry':
   hands[4]=[.69,-.35,1.60];pitches[4]=-.055
 origin=vecsample(hands,t) if clip=='attack' else Vector(hands[0])+Vector((.009*math.sin(math.tau*t),0,.009*math.sin(math.tau*t*2)))
 pitch=COMMON.sample(pitches,t) if clip=='attack' else pitches[0]+.014*math.sin(math.tau*t)
 rotation=AXIS.rotation_difference(Vector((math.cos(pitch),0,math.sin(pitch))))
 hand_pose('near',origin,rotation);BASE.set_pose('mounted.weapon',origin,rotation)
 if SHIELD:
  target=Vector((.39+.025*wave,.105,1.40+.02*wave));rot=Quaternion((0,1,0),-.05*wave)
  hand_pose('far',target,rot);BASE.set_pose('mounted.shield',target,rot)
 else:hand_pose('far',Vector((.31,.26,1.25)),Quaternion())
 bpy.context.view_layer.update();bpy.data.objects['Weapon muzzle / runtime socket'].location=ART['weapon_points'](unit)
def build(unit,faction):
 suffix='-enemy' if faction=='enemy' else '';key=unit+suffix;directory=STAGE/key;baseline=directory/'baseline';baseline.mkdir(parents=True,exist_ok=True)
 source=ROOT/f'art/blender/unit-{key}.blend';sheet=ROOT/f'public/assets/reborn/units{suffix}/{unit}.png'
 for p in [source,sheet]:backup(p,baseline/p.name)
 hashes={'source':digest(source),'sheet':digest(sheet),'sockets':digest(ROOT/'public/assets/reborn/weapon-sockets.json')}
 bpy.ops.wm.open_mainfile(filepath=str(baseline/source.name),load_ui=False)
 scene=bpy.context.scene;BASE.RIG=next(o for o in bpy.data.objects if o.type=='ARMATURE');rig=BASE.RIG
 topology_before={o.name:topology(o) for o in bpy.data.objects if o.type=='MESH'}
 bones_before={b.name:[list(b.head_local),list(b.tail_local),b.parent.name if b.parent else None] for b in rig.data.bones}
 prepare(unit);sets={}
 for clip in ['walk','attack']:
  BASE.PREVIOUS={};sets[clip]={}
  for obj in ANIMATED:
   obj.animation_data_clear();obj.animation_data_create();action=bpy.data.actions.new(f'Mounted {key} / {clip} / {obj.name}');action.use_fake_user=True;obj.animation_data.action=action;sets[clip][obj.name]=action.name
  times=sorted(set([i/256 for i in range(257)]+([.1,.6] if clip=='walk' else [])))
  for t in times:
   pose(unit,clip,t)
   for obj in ANIMATED:BASE.store_keys(obj,t*8)
  for obj in ANIMATED:
   for curve in obj.animation_data.action.fcurves:
    for point in curve.keyframe_points:point.interpolation='LINEAR'
 assert topology_before=={o.name:topology(o) for o in bpy.data.objects if o.type=='MESH'}
 assert all(bones_before[b.name]==[list(b.head_local),list(b.tail_local),b.parent.name if b.parent else None] for b in rig.data.bones if b.name in bones_before)
 gait={'nominalSpeedPxPerSecond':SPEED[unit],'referenceDisplayScale':.51,'cycleDistancePixels':round(SPEED[unit]*.520,5),'nominalCycleDurationMs':520,'motionKind':'mounted','stanceFraction':.6,'doubleSupportFrames':[0,4]}
 scene['animation_study_revision']=3;scene['animation_study_actions']=json.dumps(sets);scene['animation_study_gait']=json.dumps(gait)
 scene['animation_study_contract']='walk8x65ms=520ms; attack8x40ms=320ms; contact sprite12 at160ms; frame8 closes each action'
 scene['animation_study_family']='mounted quadrupedal horse and anatomically corrected bipedal dinosaur'
 scene.frame_start=0;scene.frame_end=8;scene.render.fps=25
 sockets=[]
 for clip in ['walk','attack']:
  for obj in ANIMATED:obj.animation_data.action=bpy.data.actions[sets[clip][obj.name]]
  for frame in range(8):
   scene.frame_set(frame);bpy.context.view_layer.update();p=world_to_camera_view(scene,scene.camera,ART['weapon_points'](unit))
   sockets.append([round(p.x*256,3),round((1-p.y)*256,3)])
 for obj in ANIMATED:obj.animation_data.action=bpy.data.actions[sets['walk'][obj.name]]
 scene.frame_set(0);ART['configure_renderer'](48);ART['save_scene'](directory/f'unit-{key}.blend')
 assert hashes=={'source':digest(source),'sheet':digest(sheet),'sockets':digest(ROOT/'public/assets/reborn/weapon-sockets.json')}
 report={'passed':True,'unit':unit,'faction':faction,'source_hashes':hashes,'production_unchanged':True,'actions':sets,'gait':gait,'sockets':sockets,
  'topology_and_materials_preserved':True,'weapon_extension':WEAPON_CHANGE,'topology_hashes':topology_before,'original_bones_preserved':bones_before,'cycle_distance_world':BASE.CYCLE_DISTANCE,
  'bearing_feet':[[o.name for o in leg['feet']] for leg in LEGS if leg['bearing']],'foot_offsets':[leg['offset'] for leg in LEGS if leg['bearing']],
  'forelimb_feet':[[o.name for o in leg['feet']] for leg in LEGS if not leg['bearing']],
  'weapon_grip_rest':list(GRIP),'weapon_bone':'mounted.weapon','shield':SHIELD,'shield_grip_rest':list(SHIELD_REST),
  'anatomy_change':'Two original front leg assemblies scaled to 48% and raised as forelimbs; rear hips shifted 0.30 forward under body' if unit=='dino-rider' else 'Four original leg chains articulated individually, diagonal trot pairs'}
 ART['write_json_atomic'](directory/'model-check.json',report);ART['write_json_atomic'](directory/'weapon-sockets.json',{unit:sockets})
 ART['write_json_atomic'](directory/'gait-metadata.partial.json',{unit:gait})
 print('MOUNTED_SOURCE_READY',key,'cycleWorld',BASE.CYCLE_DISTANCE,flush=True)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--unit',choices=list(SPEED)+['all'],default='all');parser.add_argument('--faction',choices=['player','enemy','both'],default='both')
 args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
 for unit in SPEED if args.unit=='all' else [args.unit]:
  for faction in ['player','enemy'] if args.faction=='both' else [args.faction]:build(unit,faction)
if __name__=='__main__':main()
