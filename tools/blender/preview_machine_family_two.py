from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path('art/blender/candidates/animation-v3/machine-family-2')
out=Image.new('RGB',(1024,586),(24,32,41));d=ImageDraw.Draw(out)
for row,key in enumerate(['ballista','mech']):
 for col,f in enumerate([0,3,12,15]):
  im=Image.open(p/key/'frames'/f'{f:02d}.png').convert('RGBA');out.paste(im,(256*col,293*row+26),im);d.text((256*col+8,293*row+8),f'{key} / {f}',fill='white')
out.save(p/'pose-preview.jpg',quality=93)
