from PIL import Image, ImageDraw
from pathlib import Path
import json
p=Path(__file__).parent
report=json.loads((p/'observations.json').read_text(encoding='utf-8'))
for epoch in report['epochs']:
    overview=p/epoch['overview']
    Image.open(overview).convert('RGB').save(overview.with_suffix('.jpg'),quality=90)
    sheet=Image.new('RGB',(1100,4*360),(18,25,28))
    draw=ImageDraw.Draw(sheet)
    for index,case in enumerate(epoch['cases']):
        top=index*360
        draw.text((12,top+8),case['id']+' — actual WALK above / actual COMBAT below; both teams',fill=(239,222,182))
        for offset,kind in [(28,'walkScreenshot'),(194,'combatScreenshot')]:
            original=Image.open(p/case[kind]).convert('RGB')
            # Keep native pixels around the action; originals retain the entire HUD.
            crop=original.crop((90,345,1190,510))
            sheet.paste(crop,(0,top+offset))
    sheet.save(p/(epoch['epoch']+'-actors-review.jpg'),quality=92)
print('Saved five HUD previews and five native-pixel actor review sheets')
