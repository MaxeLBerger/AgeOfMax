"""Lossless packing and genuine-render pixel audit; no synthetic pose images."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rawhash(image):return hashlib.sha256(image.tobytes()).hexdigest()
parser=argparse.ArgumentParser();parser.add_argument('--units',default='clubman,knight,mech,tank');parser.add_argument('--factions',choices=['player','both'],default='player');args=parser.parse_args()
units=args.units.split(',');records={};errors=[]
audit=json.loads((OUT/'source-audit.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',12)
for uid in units:
 for suffix in ['','-enemy'] if args.factions=='both' else ['']:
  key=uid+suffix;directory=OUT/'frames'/key;manifest=json.loads((directory/'render-manifest.json').read_text())
  assert sha(Path(manifest['source']))==manifest['sourceSha256']
  assert manifest['samples']==48 and manifest['renderDimensions']==[256,256]
  assert key in audit['sources'] and audit['sources'][key]['sourceSha256']==manifest['sourceSha256'],'Stale source audit'
  assert audit['passed'],'Source physical audit must pass before sheet approval'
  frames=[];checks=[];local_errors=[]
  for frame in range(12):
   file=directory/f'{frame:02d}.png';image=Image.open(file).convert('RGBA');assert image.size==(256,256)
   assert sha(file)==manifest['frames'][str(frame)]['sha256']
   alpha=image.getchannel('A');mask=alpha.point(lambda p:255 if p>12 else 0);bbox=mask.getbbox()
   valid=bbox and bbox[0]>=2 and bbox[1]>=2 and bbox[2]<=254 and bbox[3]<=254
   if not valid:local_errors.append(f'empty/clipped frame {frame}: {bbox}')
   checks.append({'frame':frame,'sha256':sha(file),'pixelSha256':rawhash(image),'alphaBoundsAbove12':bbox,'passed':bool(valid)})
   frames.append(image)
  hit_distinct=len({rawhash(f) for f in frames[:4]});death_distinct=len({rawhash(f) for f in frames[4:]})
  if hit_distinct!=4 or death_distinct!=8:local_errors.append(f'pose distinctness {hit_distinct}+{death_distinct}')
  sheet=Image.new('RGBA',(3072,256))
  for i,frame in enumerate(frames):sheet.paste(frame,(256*i,0))
  sheetfile=OUT/'exports'/f'reactions{suffix}'/f'{uid}.png';sheetfile.parent.mkdir(parents=True,exist_ok=True);sheet.save(sheetfile,optimize=True)
  reopened=Image.open(sheetfile).convert('RGBA')
  assert all(rawhash(reopened.crop((i*256,0,(i+1)*256,256)))==rawhash(frame) for i,frame in enumerate(frames))
  preview=Image.new('RGB',(12*160,190),(25,32,36));draw=ImageDraw.Draw(preview)
  for i,frame in enumerate(frames):
   tile=frame.resize((160,160),Image.Resampling.LANCZOS);preview.paste(tile,(i*160,27),tile)
   draw.text((i*160+5,7),('HIT ' if i<4 else 'DEATH ')+str(i if i<4 else i-4),fill=(210,220,220),font=small)
  previewfile=OUT/'review'/f'{key}.jpg';previewfile.parent.mkdir(parents=True,exist_ok=True);preview.save(previewfile,quality=90)
  # Lossless animated PNG uses the actual sampled Blender frames and agreed timing.
  apng=OUT/'review'/f'{key}.png'
  frames[0].save(apng,save_all=True,append_images=frames[1:],duration=[40]*4+[80]*7+[500],loop=0,disposal=0,blend=0)
  records[key]={'passed':not local_errors,'source':manifest['source'],'sourceSha256':manifest['sourceSha256'],'samples':manifest['samples'],
   'sheet':str(sheetfile),'sheetSha256':sha(sheetfile),'frameCount':12,'dimensions':[3072,256],
   'distinctHitFrames':hit_distinct,'distinctDeathFrames':death_distinct,'pixelIdenticalToRenderedFrames':True,
   'frames':checks,'errors':local_errors}
  errors.extend(f'{key}: {e}' for e in local_errors)
report={'version':1,'sourceAudit':{'file':str(OUT/'source-audit.json'),'sha256':sha(OUT/'source-audit.json')},'status':'pixel_checked_not_personally_accepted','passed':not errors,'teamSheets':len(records),'frames':12*len(records),
 'thresholds':{'clipAlphaThreshold':12,'edgeMarginPixels':2},'sheets':records,'errors':errors}

metadata={'version':1,'frameWidth':256,'frameHeight':256,'frameCount':12,'anchor':[.5,.92],
 'hit':{'start':0,'count':4,'frameMs':40},'death':{'start':4,'count':8,'frameMs':80},'units':{}}
for key,r in records.items():
 suffix='-enemy' if key.endswith('-enemy') else '';uid=key[:-6] if suffix else key;team='enemy' if suffix else 'player'
 metadata['units'].setdefault(uid,{})[team]={'file':f'reactions{suffix}/{uid}.png','sourceSha256':r['sourceSha256'],'sha256':r['sheetSha256']}
expected={u['id'] for u in json.loads((ROOT/'data/units.json').read_text())}
complete=not errors and set(metadata['units'])==expected and all(set(v)=={'player','enemy'} for v in metadata['units'].values())
target=OUT/'exports'/('reaction-metadata.json' if complete else 'prototype-metadata.json')
target.write_text(json.dumps(metadata,indent=2))
report['completeRuntimeMetadata']=complete
report['metadataFile']=str(target)

(OUT/'pixel-review.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'passed':report['passed'],'teamSheets':len(records),'frames':report['frames'],'errors':errors},indent=2))
