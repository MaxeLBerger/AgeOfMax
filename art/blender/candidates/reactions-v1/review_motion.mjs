/** Isolated real-sheet playback; no game state or production files touched. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {chromium} from '@playwright/test';
const out=path.dirname(fileURLToPath(import.meta.url));
const units=(process.argv[2]||'clubman,knight,mech,tank').split(',');
const label=process.argv[3]||'prototype';
if(!/^[a-z0-9-]+$/.test(label))throw Error('Unsafe review label');
const sheets=await Promise.all(units.map(async id=>{
 const file=path.join(out,'exports/reactions',id+'.png'),buffer=await fs.readFile(file);
 return {id,file,sha256:createHash('sha256').update(buffer).digest('hex'),data:'data:image/png;base64,'+buffer.toString('base64'),scale:['knight','cavalry','dino-rider','tank','cannon','ballista'].includes(id)?.51:['mech','super-heavy'].includes(id)?.57:.43};
}));
const errors=[];const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
try {
 const context=await browser.newContext({viewport:{width:1280,height:650},recordVideo:{dir:path.join(out,'review/motion'),size:{width:1280,height:650}}});
 const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
 await page.setContent('<style>body{margin:0;background:#192024}canvas{display:block}</style><canvas width="1280" height="650"></canvas>');
 await page.evaluate(async sheets=>{
  const canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d'),images=await Promise.all(sheets.map(s=>new Promise(resolve=>{const image=new Image();image.onload=()=>resolve(image);image.src=s.data;})));
  window.reactionReview={seen:Object.fromEntries(sheets.map(s=>[s.id,[]])),phase:'idle',elapsed:0,cycles:0};
  let start=performance.now();
  function tick(now){
   const elapsed=now-start,t=elapsed%2200;let f=0,phase='neutral';
   if(t>=400&&t<560){f=Math.floor((t-400)/40);phase='hit / 40 ms';}
   if(t>=960&&t<1600){f=4+Math.floor((t-960)/80);phase='death / 80 ms';}
   if(t>=1600){f=11;phase='death hold (review only)';}
   Object.assign(window.reactionReview,{phase,elapsed,cycles:Math.floor(elapsed/2200)});
   ctx.fillStyle='#192024';ctx.fillRect(0,0,1280,650);
   ctx.fillStyle='#e4eee8';ctx.font='24px Arial';ctx.fillText('Actual Blender reaction sheets | '+phase,28,42);
   ctx.font='16px Arial';ctx.fillStyle='#9cb9ad';ctx.fillText('Top: source size 256 px. Bottom: existing runtime display scales. Export 48 samples; hit 160 ms, death 640 ms.',28,73);
   sheets.forEach((s,i)=>{
    const x=160+i*320;
    ctx.strokeStyle='#4a5a55';ctx.beginPath();ctx.moveTo(i*320+12,345);ctx.lineTo((i+1)*320-12,345);ctx.stroke();
    ctx.drawImage(images[i],f*256,0,256,256,x-128,345-256*.92,256,256);
    const size=256*s.scale;
    ctx.beginPath();ctx.moveTo(i*320+12,555);ctx.lineTo((i+1)*320-12,555);ctx.stroke();
    ctx.drawImage(images[i],f*256,0,256,256,x-size*.5,555-size*.92,size,size);
    ctx.fillStyle='#e4eee8';ctx.font='18px Arial';ctx.fillText(s.id+' | frame '+f,i*320+32,604);
    if((t>=400&&t<560)||(t>=960&&t<1600))if(!window.reactionReview.seen[s.id].includes(f))window.reactionReview.seen[s.id].push(f);
   });
   requestAnimationFrame(tick);
  }requestAnimationFrame(tick);
 },sheets);
 await page.waitForTimeout(520);
 await page.screenshot({path:path.join(out,'review/'+label+'-motion-hit.jpg'),type:'jpeg',quality:93});
 await page.waitForTimeout(890);
 await page.screenshot({path:path.join(out,'review/'+label+'-motion-death.jpg'),type:'jpeg',quality:93});
 await page.waitForTimeout(5600);
 const observed=await page.evaluate(()=>window.reactionReview);
 const video=page.video();await context.close();await video.saveAs(path.join(out,'review/'+label+'-motion.webm'));
 const passed=errors.length===0&&Object.values(observed.seen).every(v=>v.length===12);
 await fs.writeFile(path.join(out,'review/'+label+'-motion-validation.json'),JSON.stringify({version:1,passed,kind:'isolated genuine-sheet playback, not a game playthrough',sheets:sheets.map(({data,...rest})=>rest),observed,errors},null,2));
 if(!passed)throw Error('Playback did not observe all 12 frames: '+JSON.stringify(observed));
 console.log(JSON.stringify({passed,observed,errors}));
} finally {await browser.close();}
