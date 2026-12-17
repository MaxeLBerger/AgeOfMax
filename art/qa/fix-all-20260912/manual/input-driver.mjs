import { chromium } from '@playwright/test';
import fs from 'node:fs/promises';
import path from 'node:path';
import { createHash } from 'node:crypto';
const dir=path.resolve('art/qa/fix-all-20260912/manual');
const url='http://127.0.0.1:5194';
await fs.mkdir(dir,{recursive:true});
async function fingerprint(){
 const files=[];
 async function walk(dir){for(const entry of await fs.readdir(dir,{withFileTypes:true})){const p=path.join(dir,entry.name);if(entry.isDirectory())await walk(p);else files.push(p.replaceAll('\\','/'));}}
 await walk('src');await walk('data');
 for (const proof of Object.values(JSON.parse(await fs.readFile('public/assets/reborn/runtime-images.json','utf8')).images)) files.push('public/assets/reborn/'+proof.file);
 files.push('.cache/fix-all-20260912/manual.mjs','e2e/vite.config.ts');
 files.push('index.html','public/assets/reborn/runtime-images.json','public/assets/reborn/gait-metadata.json','public/assets/reborn/weapon-sockets.json','public/assets/reborn/reaction-metadata.json');
 return Object.fromEntries(await Promise.all(files.sort().map(async file=>[file,createHash('sha256').update(await fs.readFile(file)).digest('hex')])));
}
if(process.argv[2]==='start'){
 if(await fs.stat(path.join(dir,'manual-playthrough.jsonl')).catch(()=>null))throw Error('Refusing to replace an existing own-play log.');
 await fs.writeFile(path.join(dir,'source-before.json'),JSON.stringify(await fingerprint(),null,2));
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--remote-debugging-port=9228']});
 const page=await browser.newPage({viewport:{width:1280,height:720}});
 const errors=[];let save=Promise.resolve();
 const record=message=>{errors.push(message);save=save.then(()=>fs.writeFile(path.join(dir,'runtime-errors.json'),JSON.stringify(errors,null,2)));};
 page.on('pageerror',e=>record(e.message));
 page.on('response',r=>{if(r.status()>=400&&r.url().includes('/assets/'))record(r.status()+' '+r.url());});
 await fs.writeFile(path.join(dir,'runtime-errors.json'),'[]');
 await page.goto(url);await page.waitForFunction(()=>window.__AGE_OF_MAX__?.scene.isActive('MenuScene'));
 console.log('Ready: normal mouse and keyboard only, actual simulation, read-only state observations.');
 await new Promise(resolve=>browser.once('disconnected',resolve));await save;
}else{
 const browser=await chromium.connectOverCDP('http://127.0.0.1:9228');
 const page=browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().startsWith(url));
 if(!page)throw Error('Own-play page is missing.');
 const actions=JSON.parse(await fs.readFile(process.argv[3],'utf8'));
 for(const a of actions){
  if(a.key){await page.keyboard.press(a.key,{delay:45});await page.waitForTimeout(100);}
  if(a.click){await page.mouse.click(...a.click);await page.waitForTimeout(180);}
  if(a.wait)await page.waitForTimeout(a.wait);
  if(a.capture)await page.screenshot({path:path.join(dir,path.basename(a.capture)),type:'jpeg',quality:80});
 }
 const state=await page.evaluate(()=>{
  const g=window.__AGE_OF_MAX__,b=g.scene.getScene('BattleScene'),u=g.scene.getScene('UIScene');
  const scenes=g.scene.getScenes(true).map(s=>s.sys.settings.key);
  if(!b.scene.isActive())return {scenes};
  const troops=group=>group.getChildren().filter(x=>x.active).map(x=>({id:x.getData('unitId'),hp:Math.round(x.getData('hp')),x:Math.round(x.x)}));
  return {scenes,difficulty:b.difficulty,time:Math.round(b.simulationTime),gold:Math.floor(b.gold),xp:b.xp,epoch:b.currentEpochIndex,enemyEpoch:b.enemyEpochIndex,
   wave:b.waveNumber,phase:b.wavePhase,hp:Math.round(b.playerBase.hp),enemyHp:Math.round(b.enemyBase.hp),paused:b.paused,over:b.gameOver,
   kills:b.kills,speed:b.simulationSpeed,player:troops(b.playerUnits),enemy:troops(b.enemyUnits),
   towers:b.turretGrid.flat().map(t=>({id:t.turretData?.id,level:t.level,x:t.x,y:t.y})),
   canEvolve:u.epochReady,abilities:u.abilityTexts.map(x=>x.text),feedback:u.feedbackText.text,
   result:u.overlay?.list.filter(x=>typeof x.text==='string').map(x=>x.text),fps:Math.round(g.loop.actualFps)};
 });
 await fs.appendFile(path.join(dir,'manual-playthrough.jsonl'),JSON.stringify({at:new Date().toISOString(),actions,state})+'\n');
 if(state.over){
  const before=JSON.parse(await fs.readFile(path.join(dir,'source-before.json'),'utf8')),after=await fingerprint();
  const sourceStable=JSON.stringify(before)===JSON.stringify(after);
  await fs.writeFile(path.join(dir,'manual-result.json'),JSON.stringify({at:new Date().toISOString(),mode:'Own decisions via real clicks and keys; no runtime state writes, bot, clock override or resource injection.',sourceStable,sourceHashes:before,result:state},null,2));
  if(!sourceStable)throw Error('Game source changed during own play.');
 }
 console.log(JSON.stringify(state));process.exit(0);
}
