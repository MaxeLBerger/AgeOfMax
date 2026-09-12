import bpy, json, hashlib, math, re, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(r'G:/Repositories/AgeOfMax');out=root/'art/qa/melee-body-fix-20260912'
sys.path.insert(0,str(root/'tools/blender'))
from export_scenes import authored_animation_actions,set_authored_animation_sample
common=set('Boot sole|Broad leather girdle|Bronze belt buckle|Calf|Ear|Eye glint|Eye socket|Jaw|Knee|Leather boot|Leg binding|Mouth|Neck|Nose|Sculpted brow|Sculpted chest waist and shoulders|Sculpted skull|Shaped pelvis|Shaped thigh|Beard|Swept hair cap|Turquoise headband|Individual hair lock|Bone necklace tooth|Fur collar tufts|Layered fur tunic fringe|Shoulder fur|Gold tabard hem|Split tailored tabard|Archer hood|Hood face opening|Cocked hat crown|Hat braid|Moustache|Sweeping felt hat brim|Steel bascinet|Nasal guard|Cheek guard|Shin greave|Thigh plate|Field helmet|Helmet chin strap|Helmet rim|Field pack|Load bearing ammunition pouch|Radio ear cup|Shoulder harness|Aether visor strip|Armoured exo helmet|Back power cell|Chest reactor|Continuous dark visor|Helmet comm disk|Sniper fitted plate carrier|Sniper padded knee protector|Sniper tailored field hood'.split('|'))
mount=set('Arched equine neck|Cloven hoof|Horse ear|Horse head|Leather saddle|Lower mount leg|Mount breast|Mount eye|Mount knee|Powerful haunch|Saddle blanket|Sculpted mount ribcage|Upper mount leg|Velvet muzzle|Brow ridge|Dinosaur cranium|Dinosaur jaw|Dorsal sail spine|Forward scaled neck|Ivory dinosaur tooth|Lateral reptile scale|Nostril|Raised ankylosaur scute|Sculpted tapering reptile tail|Three clawed toes|Eye pupil'.split('|'))
mech=set('Armoured stabilizer foot|Back heat exchanger|Bevelled mech torso|Chest reactor|Exposed knee bearing|Foot toe edge|Heat exchanger collar|Hip joint|Leg piston|Mech armoured pelvis|Mech chest insert|Mech command head|Mech visor|Shin armour|Upper mechanical leg'.split('|'))
def base(n):return re.sub(r'\.\d{3}$','',n)
def selected(unit,o):
 n=base(o.name)
 if unit=='tank':return n not in ['Muzzle bore','Muzzle brake','Tank cannon','Radio aerial']
 if unit=='ballista':return n in ['Ballista support','Ballista wagon bed','Ballista wheel','Wheel iron tyre']
 if unit=='cannon':return n in ['Artillery carriage','Gun carriage tail','Gun carriage wheel','Iron wheel rim','Wooden wheel spoke']
 if unit=='mech':return n in mech
 if unit=='super-heavy':
  if n in common:return True
  return n.startswith('Titan ') and not any(t in n.lower() for t in ['hammer','shaft','grip','gauntlet','forearm','elbow','deltoid','shoulder','pauldron','upper arm'])
 if unit=='dino-rider':
  index=int(o.name.rsplit('.',1)[1]) if re.search(r'\.\d{3}$',o.name) else 0
  if n in ['Upper mount leg','Lower mount leg','Mount knee'] and index>=2:return False
  if n=='Three clawed toes' and index>=6:return False
 return n in common or (unit in ['dino-rider','knight','cavalry'] and n in mount)
rows={}
for p in sorted((root/'art/blender').glob('unit-*.blend')):
 unit=p.stem[5:];enemy=unit.endswith('-enemy');unit=unit[:-6] if enemy else unit
 bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;assert scene.camera.data.type=='ORTHO'
 actions=authored_animation_actions(scene);scale=.57 if unit in ['mech','super-heavy'] else .51 if unit in ['dino-rider','knight','cavalry','tank','ballista','cannon'] else .43
 meshes=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and selected(unit,o)]
 assert len(meshes)>3
 b=world_to_camera_view(scene,scene.camera,Vector());coef=np.array([world_to_camera_view(scene,scene.camera,Vector(v)).x-b.x for v in [(1,0,0),(0,1,0),(0,0,1)]])
 frames=[]
 for index in range(16):
  set_authored_animation_sample(actions,index);dg=bpy.context.evaluated_depsgraph_get();bounds=[]
  for o in meshes:
   ev=o.evaluated_get(dg);mesh=ev.to_mesh();a=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',a);a=a.reshape(-1,3);m=np.array(ev.matrix_world)
   xs=((a @ m[:3,:3].T + m[:3,3]) @ coef + b.x)*256
   bounds.append({'name':o.name,'left':float(xs.min()),'right':float(xs.max())});ev.to_mesh_clear()
  lo=min(bounds,key=lambda v:v['left']);hi=max(bounds,key=lambda v:v['right'])
  frames.append({'index':index,'clip':'walk' if index<8 else 'attack','minX':lo['left'],'maxX':hi['right'],'rearPx':(128-lo['left'])*scale,'frontPx':(hi['right']-128)*scale,'rearMesh':lo['name'],'frontMesh':hi['name']})
 sheet=root/'public/assets/reborn'/('units-enemy' if enemy else 'units')/(unit+'.png')
 rear=max(f['rearPx'] for f in frames);front=max(f['frontPx'] for f in frames)
 row={'unit':unit,'faction':'enemy' if enemy else 'player','source':str(p),'sourceSha256':hashlib.sha256(p.read_bytes()).hexdigest(),'sheet':str(sheet),'sheetSha256':hashlib.sha256(sheet.read_bytes()).hexdigest(),'scale':scale,'selectedMeshes':[o.name for o in meshes],'excludedMeshes':[o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o not in meshes],'frames':frames,'envelope':{'rear':rear,'front':front},'recommended':{'rear':math.ceil(rear+1),'front':math.ceil(front+1)},'marginWorldPx':1}
 rows[unit+('-enemy' if enemy else '')]=row
 print(unit+(' enemy' if enemy else ' player')+': '+str(row['envelope'])+' => '+str(row['recommended']),flush=True)
report={'version':1,'method':'Evaluated Blender mesh vertices projected through saved orthographic render camera in each exact exported frame 0..15. Bounds exclude arms, handheld weapons, shields, banners, capes and decorative crests/feathers; core anatomy, rigid worn torso/head/leg equipment, mount tail and vehicle chassis included. No renders or .blend writes. Anterior is right in source art; enemy runtime flip swaps screen left/right. Conservative fixed hull is union of all 16 frames rounded outward plus 1 world pixel antialiasing margin.','anchorX':128,'frameSize':256,'rows':rows}
for unit,row in rows.items():
 if unit.endswith('-enemy'):continue
 other=rows[unit+'-enemy'];row['enemyEnvelopeMaxDifference']=max(abs(row['envelope'][side]-other['envelope'][side]) for side in ['rear','front'])
(out/'body-projection.json').write_text(json.dumps(report,indent=2))
