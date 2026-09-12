"""Video evidence from actual machine-family-two render frames, at their measured speed."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'art/blender/candidates/animation-v3/machine-family-2'
KEYS=['ballista','ballista-enemy','mech','mech-enemy']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13)
ffmpeg=shutil.which('ffmpeg');ffprobe=shutil.which('ffprobe');assert ffmpeg and ffprobe
reports={};sections=[]
for key in KEYS:
 d=STAGE/key;unit=key.removesuffix('-enemy');m=json.loads((d/'model-check.json').read_text())
 current=Image.open(d/'baseline'/f'{unit}.png').convert('RGBA')
 old=[current.crop((i*256,0,(i+1)*256,256)).resize((224,224),Image.Resampling.LANCZOS) for i in range(8)]
 frames=[Image.open(d/'frames'/f'{i:02d}.png').convert('RGBA').resize((224,224),Image.Resampling.LANCZOS) for i in range(16)]
 path=d/'motion-comparison.webm';tmp=d/'motion-comparison.writing.webm'
 command=[ffmpeg,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','640x336','-r','200','-i','pipe:0','-an','-c:v','libvpx-vp9','-deadline','realtime','-cpu-used','6','-crf','25','-b:v','0','-pix_fmt','yuv420p',str(tmp)]
 proc=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
 seen={'walk':set(),'attack':set()}
 for tick in range(504):
  elapsed=tick*5;attack=elapsed>=1560;t=elapsed-1560 if attack else elapsed;clip='attack' if attack else 'walk'
  oldframe=(int(t/(80 if attack else 130))%4)+(4 if attack else 0)
  cycle=320 if attack else m['gait']['nominalCycleDurationMs']
  frame=int((t%cycle)/cycle*8)+(8 if attack else 0);seen[clip].add(frame)
  board=Image.new('RGB',(640,336),(22,31,40));draw=ImageDraw.Draw(board)
  draw.text((12,8),key+' / '+('Angriff' if attack else 'Gehen / Rollen'),font=font,fill=(233,228,212))
  draw.text((12,36),'Bisher / 8 Frames',font=font,fill=(180,204,211));draw.text((332,36),'Kandidat / 16 Frames',font=font,fill=(180,204,211))
  draw.line((0,277,640,277),fill=(102,120,121))
  for x,image in [(48,old[oldframe]),(368,frames[frame])]:board.paste(image,(x,66),image)
  draw.text((12,288),f'Frame {oldframe}',font=small,fill=(230,190,112))
  draw.text((332,288),f'Frame {frame}'+(' / KONTAKT 160 ms' if frame==12 else ''),font=small,fill=(230,190,112))
  draw.text((12,314),'Vergleich im Quellmaßstab x0,875; Kamera folgt der Einheit.',font=small,fill=(164,182,191))
  proc.stdin.write(board.tobytes())
 proc.stdin.close();error=proc.stderr.read();assert proc.wait()==0,error.decode(errors='replace');os.replace(tmp,path)
 result=subprocess.run([ffprobe,'-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_read_frames:format=duration','-of','json',str(path)],capture_output=True,text=True,check=True)
 probe=json.loads(result.stdout);assert probe['streams'][0]['nb_read_frames']=='504' and probe['streams'][0]['r_frame_rate']=='200/1' and abs(float(probe['format']['duration'])-2.52)<.000001
 assert len(seen['walk'])==len(seen['attack'])==8
 report={'passed':True,'media':probe,'source_sha256':hashlib.sha256((d/f'unit-{key}.blend').read_bytes()).hexdigest(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'sampling_interval_ms':5,'walk_comparison_duration_ms':1560,'attack_comparison_duration_ms':960,'walk_cycle_ms':m['gait']['nominalCycleDurationMs'],'attack_cycle_ms':320,'contact_first_attack_video_seconds':1.72,'timing':'Both comparisons sample the same clock; the nonintegral ballista wheel period has less than5ms video quantization. Interactive review uses continuous measured time.','seen_frames':{k:sorted(v) for k,v in seen.items()}}
 (d/'video-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8');reports[key]=report
 sections.append(f'<section><h2>{key}</h2><video src="{key}/motion-comparison.webm" autoplay loop muted controls></video><p><a href="{key}/contact-sheet.jpg">Alle Phasen</a></p></section>')
(STAGE/'video-check.json').write_text(json.dumps({'passed':True,'videos':reports},indent=2),encoding='utf-8')
html='<!doctype html><html lang="de"><meta charset="utf-8"><title>Balliste und Mech – Bewegungsvergleich</title><style>body{margin:24px;background:#121b23;color:#e4ebee;font:16px system-ui}main{max-width:1320px;margin:auto}.cards{display:grid;grid-template-columns:1fr 1fr;gap:20px}video{width:100%}a{color:#e7bf7a}p{line-height:1.5;color:#b8cbd5}</style><main><h1>Balliste und Mech: Bewegungsvergleich</h1><p>Links bisheriger Stand, rechts echte Blender-Frames bei derselben Zeitbasis. 1560ms Bewegung und960ms Angriff. Mech:520ms Gangzyklus; Balliste:gemessener22,5°-Radabschnitt in131,524ms. Videoabtastung alle5ms; beide Angriffe treffen nach160ms. Isolierte Kandidaten, keine gespielte Partie.</p><div class="cards">'+''.join(sections)+'</div><p><a href="review.html">Interaktive Prüfung mit Pause, Einzelbildern, Wegstrecke und Waffenankern</a></p></main></html>'
(STAGE/'video-review.html').write_text(html,encoding='utf-8')
print(json.dumps({'passed':True,'videos':len(reports),'frames_each':504,'duration_ms':2520}))
