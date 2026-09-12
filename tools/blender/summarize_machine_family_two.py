"""Summarize already validated Ballista/Mech sources; no production writes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'art/blender/candidates/animation-v3/machine-family-2'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
 t=p.with_name(p.name+'.writing');t.write_text(json.dumps(v,indent=2),encoding='utf-8');os.replace(t,p)
audit=read(STAGE/'source-audit.json');render=read(STAGE/'render-check.json');playback=read(STAGE/'playback-check.json')
assert audit['passed'] and render['passed'] and playback['passed']
manifest={'version':1,'animationLayoutVersion':3,'status':'complete isolated candidate; awaiting root visual acceptance and global animation migration',
'date':datetime.now(timezone.utc).isoformat(),'frameSize':[256,256],'sheetSize':[4096,256],'frameCount':16,
'walkFrames':list(range(8)),'attackFrames':list(range(8,16)),'attackFrameDurationMs':40,'attackDurationMs':320,
'contactFrame':12,'contactDelayMs':160,'sourceCount':4,'sheetCount':4,'mainRenderedFrames':64,'separateClosureRenders':8,
'totalSourceAndSheetBytes':0,'units':{},'checks':{'source':'source-audit.json','render':'render-check.json','playback':'playback-check.json','source_preservation':'source-preservation.json','render_provenance':'render-provenance.json','video_probe':'video-check.json','video_browser':'video-playback-check.json','regular_exporter':'../exporter-audits/machine-family-2/validation.json','castle_hud':'hud-castle-animations.jpg','future_hud':'hud-future-animations.jpg'},
'productionChanged':False}
gaits={};sockets={}
for key in ['ballista','ballista-enemy','mech','mech-enemy']:
 unit=key.removesuffix('-enemy');d=STAGE/key;m=read(d/'model-check.json')
 source=d/f'unit-{key}.blend';sheet=d/f'{key}-16.png'
 assert sha(source)==audit['units'][key]['source_sha256']==render['units'][key]['source_sha256']==m['candidate_sha256']
 assert sha(sheet)==render['units'][key]['sheet_sha256']
 assert all(sha(ROOT/p)==v for p,v in m['source_hashes'].items())
 entry={'source':str(source.relative_to(STAGE)).replace('\\','/'),'source_sha256':sha(source),'source_bytes':source.stat().st_size,
 'sheet':str(sheet.relative_to(STAGE)).replace('\\','/'),'sheet_sha256':sha(sheet),'sheet_bytes':sheet.stat().st_size,
 'actions':m['actions'],'gait':m['gait'],'sockets':m['sockets'],'preserved_original_hashes':m['source_hashes']}
 manifest['units'][key]=entry;manifest['totalSourceAndSheetBytes']+=entry['source_bytes']+entry['sheet_bytes']
 if unit in gaits:assert gaits[unit]==m['gait'] and sockets[unit]==m['sockets']
 else:gaits[unit]=m['gait'];sockets[unit]=m['sockets']
write(STAGE/'batch-manifest.json',manifest);write(STAGE/'gait-metadata.partial.json',gaits);write(STAGE/'weapon-sockets.json',sockets)
print(json.dumps({'passed':True,'sources':4,'sheets':4,'bytes':manifest['totalSourceAndSheetBytes'],'gaits':gaits},indent=2))
