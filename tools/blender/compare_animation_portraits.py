"""Verify every reexport portrait against exact frame-zero pixels of its accepted sheet."""
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'art/blender/candidates/animation-v3/complete-reexport'
def sha(content):return hashlib.sha256(content).hexdigest()
def decoded(content,size):
 with Image.open(BytesIO(content)) as image:image.verify()
 with Image.open(BytesIO(content)) as image:
  if image.format!='PNG' or image.mode!='RGBA' or image.size!=size:raise ValueError(f'Expected RGBA PNG {size}, got {image.format} {image.mode} {image.size}')
  return image.copy()
def main():
 pixel_file=STAGE/'pixel-validation.json';render_file=STAGE/'render-validation.json'
 pixel_bytes=pixel_file.read_bytes();render_bytes=render_file.read_bytes()
 pixel=json.loads(pixel_bytes);render=json.loads(render_bytes)
 if not pixel['passed'] or not render['passed'] or pixel['renderReport']['sha256']!=sha(render_bytes):raise ValueError('A current complete pixel acceptance report is required.')
 ids=[u['id'] for u in json.loads((ROOT/'data/units.json').read_bytes())]
 if len(ids)!=20 or len(set(ids))!=20:raise ValueError('Expected exactly twenty unique unit types.')
 keys={u+s for u in ids for s in ['', '-enemy']}
 if set(pixel['sheets'])!=keys:raise ValueError('Expected both accepted sheets for every unit.')
 report={'version':1,'passed':False,'portraitCount':40,'createdAt':datetime.now(timezone.utc).isoformat(),
  'scope':'Read-only pixel equality of forty real reexport portraits and their corresponding verified sheet frame zero.',
  'pixelValidationReport':{'file':str(pixel_file.resolve()),'sha256':sha(pixel_bytes)},
  'renderReport':{'file':str(render_file.resolve()),'sha256':sha(render_bytes)},'portraits':{},'errors':[]}
 watched={pixel_file:sha(pixel_bytes),render_file:sha(render_bytes)}
 for uid in ids:
  for suffix in ['', '-enemy']:
   key=uid+suffix;sheet_file=STAGE/'exports'/('units'+suffix)/(uid+'.png');portrait_file=STAGE/'exports'/('portraits'+suffix)/(uid+'.png')
   row={'passed':False,'sheetFile':str(sheet_file.resolve()),'sheetSha256':None,'portraitFile':str(portrait_file.resolve()),'portraitSha256':None,'frame':0,'dimensions':[256,256],'alphaIdentical':False,'rgbaIdentical':False,'errors':[]}
   report['portraits'][key]=row
   try:
    sheet_bytes=sheet_file.read_bytes();portrait_bytes=portrait_file.read_bytes()
    row['sheetSha256']=sha(sheet_bytes);row['portraitSha256']=sha(portrait_bytes)
    if not pixel['sheets'][key]['passed'] or pixel['sheets'][key]['sha256']!=row['sheetSha256'] or Path(pixel['sheets'][key]['file']).resolve()!=sheet_file.resolve():raise ValueError('Sheet differs from the accepted pixel report.')
    frame=decoded(sheet_bytes,(4096,256)).crop((0,0,256,256));portrait=decoded(portrait_bytes,(256,256))
    row['alphaIdentical']=frame.getchannel('A').tobytes()==portrait.getchannel('A').tobytes()
    row['rgbaIdentical']=frame.tobytes()==portrait.tobytes()
    if not row['alphaIdentical'] or not row['rgbaIdentical']:raise ValueError('Portrait differs from exact sheet frame-zero pixels.')
    watched[sheet_file]=row['sheetSha256'];watched[portrait_file]=row['portraitSha256'];row['passed']=True
   except (OSError,ValueError,KeyError) as error:row['errors'].append(str(error));report['errors'].append(key+': '+str(error))
 for file,expected in watched.items():
  if not file.is_file() or sha(file.read_bytes())!=expected:report['errors'].append('Bound input changed while checking: '+str(file))
 report['passed']=not report['errors'] and len(report['portraits'])==40 and all(row['passed'] for row in report['portraits'].values())
 output=STAGE/'portrait-validation.json';temporary=output.with_suffix('.writing.json');temporary.write_text(json.dumps(report,indent=2),encoding='utf-8');temporary.replace(output)
 print(json.dumps({'passed':report['passed'],'portraitCount':40,'rgbaIdentical':all(row['rgbaIdentical'] for row in report['portraits'].values()),'alphaIdentical':all(row['alphaIdentical'] for row in report['portraits'].values()),'errors':report['errors']},indent=2))
 return 0 if report['passed'] else 1
if __name__=='__main__':sys.exit(main())
