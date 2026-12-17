/** Synthetic real-render load check. CPU throttling is a lab scenario, not a physical phone. */
import { chromium } from '@playwright/test';
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
const baseURL=process.env.QA_BASE_URL??'http://127.0.0.1:5194';
const output=process.env.QA_PERFORMANCE_OUTPUT??'art/qa/fix-all-20260912/performance.json';
const sourceFiles=['src/scenes/BattleScene.ts','src/scenes/UIScene.ts','src/game/unitBody.ts','src/game/UnitReactions.ts','src/audio/SoundEngine.ts','public/assets/reborn/runtime-images.json'];
const fingerprints=async()=>Object.fromEntries(await Promise.all(sourceFiles.map(async file=>[file,createHash('sha256').update(await fs.readFile(file)).digest('hex')])));
const sourceBefore=await fingerprints();
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const scenarios=[{name:'desktop-1x',width:1280,height:720,speed:1,cpu:1},{name:'desktop-4x',width:1280,height:720,speed:4,cpu:1},{name:'compact-throttled',width:740,height:360,speed:4,cpu:4}];
const rows=[];
try {
 for(const scenario of scenarios){
  const page=await browser.newPage({viewport:{width:scenario.width,height:scenario.height}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400&&r.url().includes('/assets/'))errors.push(r.status()+' '+r.url());});
  const cdp=await page.context().newCDPSession(page);await cdp.send('Performance.enable');
  const started=Date.now();await page.goto(baseURL);await page.waitForFunction(()=>window.__AGE_OF_MAX__?.scene.isActive('MenuScene'),undefined,{timeout:40000});
  const bootMs=Date.now()-started;
  const click=async(x,y)=>{const rect=await page.locator('canvas').boundingBox();await page.mouse.click(rect.x+x*rect.width/1280,rect.y+y*rect.height/720);};
  await click(250,370);await page.waitForFunction(()=>window.__AGE_OF_MAX__.scene.isActive('DifficultyScene'));await click(1050,610);
  await page.waitForFunction(()=>window.__AGE_OF_MAX__.scene.getScene('BattleScene')?.playerBase);
  const setup=await page.evaluate(speed=>{
   const game=window.__AGE_OF_MAX__,b=game.scene.getScene('BattleScene');
   while(b.currentEpochIndex<4){b.xp=b.epochs[b.currentEpochIndex].xpToNext;b.advanceEpoch();}
   b.enemyEpochIndex=4;b.phaseEndsAt=Number.MAX_SAFE_INTEGER;b.wavePhase='prepare';b.wavePlan=null;b.gold=1000000;
   b.playerBase.hp=b.playerBase.maxHp=1e9;b.enemyBase.hp=b.enemyBase.maxHp=1e9;
   for(const side of ['player','enemy']){
    const group=side==='player'?b.playerUnits:b.enemyUnits;
    for(const old of group.getChildren())if(old.active)b.recycleUnit(old);
    const ids=['laser-soldier','plasma-trooper'];
    for(let i=0;i<24;i++){
     if(!b.spawnUnitByData(side,b.unitsDatabase.find(x=>x.id===ids[i%ids.length])))throw Error('Stress recruitment failed '+side+'/'+i);
     const unit=group.getChildren().filter(u=>u.active).sort((a,c)=>c.getData('uid')-a.getData('uid'))[0];
     const row=i%3,x=side==='player'?510-Math.floor(i/3)*42:770+Math.floor(i/3)*42,y=500+[-13,0,13][row];
     unit.body.reset(x,y);unit.setData('formationRow',row);unit.setData('hp',1e7);unit.setData('maxHp',1e7);unit.currentHp=1e7;
     unit.setData('walkPhase',{previousX:x,phase:0});
    }
   }
   b.setSimulationSpeed(speed);
   const gl=game.renderer.gl,ext=gl?.getExtension('WEBGL_debug_renderer_info');
   return{units:b.playerUnits.countActive(true)+b.enemyUnits.countActive(true),renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'unavailable',
    viewport:{width:innerWidth,height:innerHeight},reducedMotion:game.registry.get('settings').reducedMotion===true};
  },scenario.speed);
  await page.waitForTimeout(1200);await cdp.send('Emulation.setCPUThrottlingRate',{rate:scenario.cpu});
  const before=(await cdp.send('Performance.getMetrics')).metrics;
  const sample=await page.evaluate(()=>new Promise(resolve=>{
   const game=window.__AGE_OF_MAX__,b=game.scene.getScene('BattleScene'),frames=[];let previous=performance.now(),start=previous,maxObjects=0,maxEffects=0,maxShots=0,minUnits=48;
   const listener=()=>{
    const now=performance.now();frames.push(now-previous);previous=now;
    maxObjects=Math.max(maxObjects,b.children.list.length);maxEffects=Math.max(maxEffects,b.effects.activeCount);
    maxShots=Math.max(maxShots,b.projectiles.countActive(true));minUnits=Math.min(minUnits,b.playerUnits.countActive(true)+b.enemyUnits.countActive(true));
   };
   game.events.on('postrender',listener);
   setTimeout(()=>{
    game.events.off('postrender',listener);const duration=performance.now()-start;frames.sort((a,c)=>a-c);
    resolve({durationMs:duration,frames:frames.length,fps:frames.length*1000/duration,p50Ms:frames[Math.floor(frames.length*.5)],p95Ms:frames[Math.floor(frames.length*.95)],p99Ms:frames[Math.floor(frames.length*.99)],maxFrameMs:frames.at(-1),maxObjects,maxEffects,maxShots,minUnits,paused:b.paused,gameOver:b.gameOver});
   },10000);
  }));
  const after=(await cdp.send('Performance.getMetrics')).metrics;
  const metric=(list,key)=>list.find(x=>x.name===key)?.value??0;
  rows.push({...scenario,bootMs,setup,...sample,frameBudget:{minFps:scenario.cpu===1?55:30,maxP95Ms:scenario.cpu===1?33.5:67},meetsFrameBudget:sample.fps >= (scenario.cpu===1?55:30) && sample.p95Ms <= (scenario.cpu===1?33.5:67),jsHeapBytes:metric(after,'JSHeapUsedSize'),mainThreadBusySeconds:metric(after,'TaskDuration')-metric(before,'TaskDuration'),errors});
  await page.close();
 }
}finally{await browser.close();}
const sourceAfter=await fingerprints();
const data={at:new Date().toISOString(),scope:'Real Chrome rendering of deliberately arranged 48 invulnerable ranged troops; real physics/projectiles/FX/audio. Fourfold CPU throttling approximates contention, not a measured physical mobile device.',passed:rows.every(r=>r.errors.length===0&&!r.paused&&!r.gameOver&&r.minUnits===48&&r.frames>200&&r.maxEffects<=180&&r.meetsFrameBudget)&&JSON.stringify(sourceBefore)===JSON.stringify(sourceAfter),sourcesStable:JSON.stringify(sourceBefore)===JSON.stringify(sourceAfter),sourceHashes:sourceBefore,scenarios:rows};
await fs.mkdir(path.dirname(output),{recursive:true});await fs.writeFile(output,JSON.stringify(data,null,2)+'\n');console.log(JSON.stringify(data,null,2));if(!data.passed)process.exitCode=1;
