"""Read-only reopened mounted geometry audit: feet, saddle, grip, loops and sockets."""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_mounted_animation_study as B
import audit_animation_study as C
def audit(unit,faction):
 suffix='-enemy' if faction=='enemy' else '';key=unit+suffix;directory=B.STAGE/key
 model=json.loads((directory/'model-check.json').read_text());source=directory/f'unit-{key}.blend';before=B.digest(source)
 bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
 scene=bpy.context.scene;rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');body=bpy.data.objects['Mounted study / body and saddle']
 actions=json.loads(scene['animation_study_actions']);gait=json.loads(scene['animation_study_gait'])
 assert gait==model['gait'] and len(gait)==7
 assert model['topology_hashes']=={o.name:B.topology(o) for o in bpy.data.objects if o.type=='MESH'}
 feet=[[bpy.data.objects[n] for n in names] for names in model['bearing_feet']]
 forefeet=[[bpy.data.objects[n] for n in names] for names in model['forelimb_feet']]
 meshes=[o for o in bpy.data.objects if o.type=='MESH']
 def evaluate(clip,time):
  for name,action in actions[clip].items():bpy.data.objects[name].animation_data.action=bpy.data.actions[action]
  scene.frame_set(math.floor(time),subframe=time%1);bpy.context.view_layer.update()
 def groupcenter(objects):return sum([C.center(o) for o in objects],Vector())/len(objects)
 evaluate('walk',0);start={o.name:C.center(o) for o in meshes}
 evaluate('walk',8);loop=max((C.center(o)-start[o.name]).length for o in meshes)
 evaluate('attack',8);recovery=max((C.center(o)-start[o.name]).length for o in meshes)
 evaluate('attack',0);entry=max((C.center(o)-start[o.name]).length for o in meshes)
 evaluate('walk',0)
 seat_ref=body.matrix_world.inverted()@C.center(bpy.data.objects['Shaped pelvis'])
 boot_ref=[body.matrix_world.inverted()@C.center(bpy.data.objects[n]) for n in ['Boot sole','Boot sole.001']]
 sole_ref=[min(v.z for o in group for v in C.vertices(o)) for group in feet]
 foot_drift=stance_error=ground_error=grip_error=shield_error=marker_error=socket_error=seat_error=boot_error=surface_gap=0
 lowest=100;fore_minimum=100;stance_first={};attack_first=None;frames=[]
 right=scene.camera.matrix_world.to_3x3().col[0].copy();right.z=0;right.normalize()
 for clip in ['walk','attack']:
  for index in range(513):
   time=index/64;t=time/8;evaluate(clip,time);positions=[groupcenter(group) for group in feet]
   ground=[min(v.z for o in group for v in C.vertices(o)) for group in feet];lowest=min(lowest,min(ground))
   if forefeet:fore_minimum=min(fore_minimum,min(v.z for group in forefeet for o in group for v in C.vertices(o)))
   if clip=='attack':
    if attack_first is None:attack_first=positions
    foot_drift=max(foot_drift,max((p-q).length for p,q in zip(positions,attack_first)))
   for leg,(p,offset) in enumerate(zip(positions,model['foot_offsets'])):
    phase=t+offset
    if clip=='attack' or phase%1<.6:
     ground_error=max(ground_error,abs(ground[leg]-sole_ref[leg]))
     if clip=='walk':
      advected=p+right*model['cycle_distance_world']*t;group=(leg,math.floor(phase))
      if group not in stance_first:stance_first[group]=advected
      stance_error=max(stance_error,(advected-stance_first[group]).length)
   delta=rig.pose.bones['mounted.weapon'].matrix@rig.data.bones['mounted.weapon'].matrix_local.inverted()
   grip_error=max(grip_error,(C.center(bpy.data.objects['Hand'])-rig.matrix_world@delta@Vector(model['weapon_grip_rest'])).length)
   if model['shield']:
    shield_delta=rig.pose.bones['mounted.shield'].matrix@rig.data.bones['mounted.shield'].matrix_local.inverted()
    shield_error=max(shield_error,(C.center(bpy.data.objects['Hand.001'])-rig.matrix_world@shield_delta@Vector(model['shield_grip_rest'])).length)
   point=B.ART['weapon_points'](unit);marker_error=max(marker_error,(point-bpy.data.objects['Weapon muzzle / runtime socket'].matrix_world.translation).length)
   seat_error=max(seat_error,(body.matrix_world.inverted()@C.center(bpy.data.objects['Shaped pelvis'])-seat_ref).length)
   boot_error=max(boot_error,max((body.matrix_world.inverted()@C.center(bpy.data.objects[n])-p).length for n,p in zip(['Boot sole','Boot sole.001'],boot_ref)))
  for frame in range(8):
   evaluate(clip,frame);p=world_to_camera_view(scene,scene.camera,B.ART['weapon_points'](unit));socket_error=max(socket_error,(Vector((p.x*256,(1-p.y)*256))-Vector(model['sockets'][frame+(8 if clip=='attack' else 0)])).length)
   grounded=[abs(min(v.z for o in group for v in C.vertices(o))-sole_ref[i])<.001 for i,group in enumerate(feet)]
   frames.append({'clip':clip,'frame':frame,'grounded_feet':grounded})
   # Measure actual weapon shaft distance to the hand center; radii overlap is expected.
   shaft=bpy.data.objects['Carved club handle' if unit=='dino-rider' else 'Long ash spear'];e=shaft.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh()
   points=[e.matrix_world@v.co for v in mesh.vertices];tree=BVHTree.FromPolygons(points,[list(p.vertices) for p in mesh.polygons]);e.to_mesh_clear()
   surface_gap=max(surface_gap,tree.find_nearest(C.center(bpy.data.objects['Hand']))[3])
 evaluate('attack',4)
 head=bpy.data.objects['Dinosaur cranium' if unit=='dino-rider' else 'Horse head']
 contact=B.ART['weapon_points'](unit);head_points=C.vertices(head)
 clearance=contact.dot(right)-max(p.dot(right) for p in head_points)
 projected_clearance=world_to_camera_view(scene,scene.camera,contact).x*256-max(world_to_camera_view(scene,scene.camera,p).x*256 for p in head_points)
 assert clearance>.30 and projected_clearance>9,('forward contact clearance',key,clearance,projected_clearance)
 shared_support=[r['frame'] for r in frames if r['clip']=='walk' and all(r['grounded_feet'])]
 current={'source':B.digest(B.ROOT/f'art/blender/unit-{key}.blend'),'sheet':B.digest(B.ROOT/f'public/assets/reborn/units{suffix}/{unit}.png'),'sockets':B.digest(B.ROOT/'public/assets/reborn/weapon-sockets.json')}
 record={'passed':False,'samples_per_clip':513,'bearing_leg_count':len(feet),'forelimb_count':len(forefeet),'loop_seam_world':loop,'recovery_seam_world':recovery,'entry_seam_world':entry,
  'attack_contact_ahead_of_head_world':clearance,'attack_contact_ahead_of_head_pixels':projected_clearance,'weapon_extension':model['weapon_extension'],'attack_foot_drift_world':foot_drift,'advected_stance_drift_world':stance_error,'ground_level_error_world':ground_error,
  'grip_error_world':grip_error,'shield_grip_error_world':shield_error,'hand_center_to_actual_shaft_surface_world':surface_gap,
  'rider_pelvis_drift_relative_to_saddle_body_world':seat_error,'rider_boot_drift_relative_to_saddle_body_world':boot_error,
  'lowest_bearing_vertex_world_z':lowest,'lowest_raised_forelimb_vertex_world_z':fore_minimum if forefeet else None,
  'marker_subframe_error_world':marker_error,'socket_projection_error_pixels':socket_error,'measured_all_feet_support_frames':shared_support,
  'frames':frames,'production_unchanged':current==model['source_hashes'],'staged_source_unchanged':B.digest(source)==before,'source_sha256':before,'anatomy_change':model['anatomy_change']}
 path=B.STAGE/'source-audit.json';records=json.loads(path.read_text()) if path.exists() else {};records[key]=record;B.ART['write_json_atomic'](path,records)
 assert loop<.0001 and recovery<.0001 and entry<.0001,('seams',key,loop,recovery,entry)
 assert foot_drift<.001 and stance_error<.001 and ground_error<.001,('ground',key,foot_drift,stance_error,ground_error)
 assert grip_error<.003 and shield_error<.003 and surface_gap<.07,('grip',key,grip_error,shield_error,surface_gap)
 assert seat_error<.001 and boot_error<.001,('saddle',key,seat_error,boot_error)
 assert marker_error<.006 and socket_error<.001,('socket',key,marker_error,socket_error)
 assert shared_support==gait['doubleSupportFrames'] and lowest>0
 assert not forefeet or fore_minimum>.65
 assert current==model['source_hashes'] and B.digest(source)==before
 record['passed']=True;records[key]=record;B.ART['write_json_atomic'](path,records)
 print('MOUNTED_AUDIT_PASSED',key,json.dumps({k:v for k,v in record.items() if k!='frames'}),flush=True)
 return model
def main():
 p=argparse.ArgumentParser();p.add_argument('--faction',choices=['player','enemy','both'],default='both');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
 models={}
 for unit in B.SPEED:
  for faction in ['player','enemy'] if args.faction=='both' else [args.faction]:
   models[unit+('-enemy' if faction=='enemy' else '')]=audit(unit,faction)
 if args.faction=='both':
  sockets={};gaits={}
  for unit in B.SPEED:
   assert models[unit]['sockets']==models[unit+'-enemy']['sockets'];sockets[unit]=models[unit]['sockets'];gaits[unit]=models[unit]['gait']
  B.ART['write_json_atomic'](B.STAGE/'weapon-sockets.json',sockets);B.ART['write_json_atomic'](B.STAGE/'gait-metadata.partial.json',gaits)
if __name__=='__main__':main()
