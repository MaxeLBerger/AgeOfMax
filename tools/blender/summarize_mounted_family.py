"""Assemble a hash-checked handoff for the isolated mounted animation family."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'art/blender/candidates/animation-v3/mounted-family'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):return json.loads((STAGE/name).read_text(encoding='utf-8'))
source=read('source-audit.json');render=read('render-check.json');preservation=read('preservation-check.json');playback=read('playback-check.json')
export_path=STAGE.parent/'exporter-audits/mounted-family/validation.json';export=json.loads(export_path.read_text())
assert export['passed'] and playback['passed'] and not playback['errors']
rows={}
for u in ['knight','cavalry','dino-rider']:
 for suffix in ['', '-enemy']:
  key=u+suffix;directory=STAGE/key;blend=directory/f'unit-{key}.blend';sheet=directory/f'{key}-16.png';model=json.loads((directory/'model-check.json').read_text())
  assert source[key]['passed'] and render[key]['passed'] and preservation[key]['passed']
  assert sha(blend)==source[key]['source_sha256']==render[key]['source_sha256']==preservation[key]['candidate_sha256']
  assert sha(sheet)==render[key]['sheet_sha256']
  assert source[key]['samples_per_clip']==513 and render[key]['unique_walk_frames']==render[key]['unique_attack_frames']==8
  assert model['source_hashes']=={'source':sha(ROOT/f'art/blender/unit-{key}.blend'),'sheet':sha(ROOT/f'public/assets/reborn/units{suffix}/{u}.png'),'sockets':sha(ROOT/'public/assets/reborn/weapon-sockets.json')}
  manifest=json.loads((directory/'frame-manifest.json').read_text());assert len(manifest)==18
  for name,frame in manifest.items():assert frame['source_sha256']==sha(blend) and frame['png_sha256']==sha(directory/'frames'/name)
  rows[key]={'source':str(blend.relative_to(ROOT)).replace('\\','/'),'source_sha256':sha(blend),'sheet':str(sheet.relative_to(ROOT)).replace('\\','/'),'sheet_sha256':sha(sheet),'frame_count':16,'closure_images':2,'gait':model['gait'],'source_samples_per_clip':513,'canonical_inputs_unchanged':True}
for u in ['knight','cavalry','dino-rider']:assert rows[u]['sheet_sha256']!=rows[u+'-enemy']['sheet_sha256']
hud={}
for epoch,unit in [('stone','dino-rider'),('castle','knight'),('renaissance','cavalry')]:
 proof=read('hud-'+epoch+'.json');assert not proof['errors'] and len(proof['shown'])==2
 for item in proof['shown']:
  key=item['texture'].removesuffix('-animation-review');assert key in [unit,unit+'-enemy'] and item['frame']==12 and item['scale']==[.51,.51]
  assert proof['sheetSha256'][key]==rows[key]['sheet_sha256']
 image=STAGE/f'hud-{epoch}-animations.jpg';hud[epoch]={'file':str(image.relative_to(ROOT)).replace('\\','/'),'sha256':sha(image),'proof':proof}
reports=['source-audit.json','render-check.json','preservation-check.json','playback-check.json','gait-metadata.partial.json','weapon-sockets.json']
report={'passed':True,'scope':'Complete isolated mounted candidate family; no runtime promotion or gameplay victory is claimed.','units':rows,'regular_export_audit':{'path':str(export_path.relative_to(ROOT)).replace('\\','/'),'sha256':sha(export_path),'rendered':export['rendered'],'units':export['units']},'hud':hud,'report_sha256':{n:sha(STAGE/n) for n in reports},'limits':['Eight discrete walk poses retain sampling holds; continuous planted-foot audit does not claim continuously skinned runtime motion.','HUD scenes deliberately set units/resources/epochs and pause; they are visual technical tests, not earned matches.','All six videos were decoded and looped by a separate Chrome; human visual inspection covers pose sheets and HUD stills.','Canonical model geometry and public sheets were not promoted; root acceptance and integration are separate.']}
p=STAGE/'delivery-check.json';tmp=p.with_suffix('.writing');tmp.write_text(json.dumps(report,indent=2),encoding='utf-8');tmp.replace(p)
print(json.dumps({'passed':True,'units':len(rows),'rendered_frames':108,'sheets':6,'videos':len(playback['videos']),'regular_export_marker_max_error_pixels':max(x['markerMaxErrorPixels'] for x in export['units'].values()),'hud_epochs':list(hud)},indent=2))
