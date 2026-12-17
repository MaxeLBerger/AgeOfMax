"""Render genuine saved reaction poses; never read/transform product PNGs."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools/blender'))
import export_scenes as EXPORT
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
parser=argparse.ArgumentParser();parser.add_argument('--units',default='clubman,knight,mech,tank');parser.add_argument('--factions',choices=['player','both'],default='player');parser.add_argument('--samples',type=int,default=48);parser.add_argument('--frames',default=','.join(map(str,range(12))))
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
frames=[int(f) for f in args.frames.split(',')];assert len(set(frames))==len(frames) and all(0<=f<12 for f in frames)
records={};start=time.time()
for uid in args.units.split(','):
 for suffix in ['','-enemy'] if args.factions=='both' else ['']:
  key=uid+suffix;source=OUT/'sources'/f'unit-{key}.blend';source_hash=sha(source)
  bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene
  assert scene['reaction_revision']==1
  actions=json.loads(scene['reaction_actions'])
  EXPORT.configure_renderer(args.samples)
  assert scene.render.engine=='CYCLES' and scene.cycles.samples==args.samples==48
  assert [scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage]==[256,256,100]
  record={'source':str(source),'sourceSha256':source_hash,'samples':args.samples,'renderDimensions':[256,256],'engine':scene.render.engine,'cyclesSamples':scene.cycles.samples,'device':scene.cycles.device,'computeDeviceType':bpy.context.preferences.addons['cycles'].preferences.compute_device_type,
   'camera':{'name':scene.camera.name,'matrix':[list(r) for r in scene.camera.matrix_world],'orthoScale':scene.camera.data.ortho_scale},
   'frames':{}}
  for frame in frames:
   clip='hit' if frame<4 else 'death';local=frame if frame<4 else frame-4
   for name,action in actions[clip].items():bpy.data.objects[name].animation_data.action=bpy.data.actions[action]
   scene.frame_set(local);bpy.context.view_layer.update()
   file=OUT/'frames'/key/f'{frame:02d}.png';time_before=time.time();EXPORT.render_atomic(file)
   record['frames'][str(frame)]={'file':str(file),'sha256':sha(file),'clip':clip,'sourceFrame':local,'renderSeconds':time.time()-time_before}
  assert sha(source)==source_hash
  file=OUT/'frames'/key/'render-manifest.json';file.write_text(json.dumps(record,indent=2))
  records[key]=record
  print('REACTION_RENDER_READY',key,len(frames),'ELAPSED',round(time.time()-start,1),flush=True)
(OUT/'last-render.json').write_text(json.dumps({'status':'rendered_not_visually_accepted','elapsedSeconds':time.time()-start,
 'renderedFrames':sum(len(v['frames']) for v in records.values()),'sources':records},indent=2))
