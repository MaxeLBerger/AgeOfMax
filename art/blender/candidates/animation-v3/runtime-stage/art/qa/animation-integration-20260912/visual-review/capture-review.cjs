const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('@playwright/test');
const output = __dirname;
const url = 'http://127.0.0.1:5195/';
const report = { startedAt: new Date().toISOString(), url, kind: 'technical visual review; no earned playthrough', setup: 'Independent fresh Chrome context. Initial epoch, gold, wave hold, unit spawning and placement only. Real simulation at 1x thereafter; no frame, phase, speed, HP or attack-time forcing after setup.', errors: [], epochs: [] };
async function clickGame(page,x,y) { const box=await page.locator('canvas').boundingBox();await page.mouse.click(box.x+x*box.width/1280,box.y+y*box.height/720); }
async function active(page,key) { await page.waitForFunction(key=>window.__AGE_OF_MAX__?.scene.isActive(key),key,{timeout:30000}); }
async function start(page) {
 await page.goto(url);await active(page,'MenuScene');await clickGame(page,250,370);await active(page,'DifficultyScene');await clickGame(page,640,370);await clickGame(page,1050,610);await active(page,'BattleScene');await page.waitForFunction(()=>!!window.__AGE_OF_MAX__.scene.getScene('BattleScene').playerBase);
}
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--disable-background-timer-throttling','--disable-renderer-backgrounding']});
 const context=await browser.newContext({viewport:{width:1280,height:720},deviceScaleFactor:1});
 try {
  for (const [epochIndex,epoch] of ['stone','castle','renaissance','modern','future'].entries()) {
   const page=await context.newPage();const errors=[];
   page.on('pageerror',e=>errors.push({type:'pageerror',message:e.message}));
   page.on('console',message=>{if(message.type()==='error')errors.push({type:'console',message:message.text()});});
   page.on('response',response=>{if(response.status()>=400)errors.push({type:'http',status:response.status(),url:response.url()});});
   await start(page);
   const setup=await page.evaluate(({epochIndex,epoch})=>{
    const game=window.__AGE_OF_MAX__,b=game.scene.getScene('BattleScene'),ui=game.scene.getScene('UIScene');
    b.phaseEndsAt=b.simulationTime+60000;b.currentEpochIndex=epochIndex;b.enemyEpochIndex=epochIndex;b.gold=10000;b.xp=0;
    for(const side of ['player','enemy']) {const base=side==='player'?b.playerBase:b.enemyBase;base.maxHp=b.getBaseMaxHP(epochIndex,side);base.hp=base.maxHp;b.updateBaseHealthBar(side);}
    b.updateBackground();b.syncInitialStateToUI();
    const definitions=b.unitsDatabase.filter(unit=>unit.epoch===epoch);
    const texture = key=>{const t=game.textures.get(key),source=t.getSourceImage();return {key,source:source.src,width:source.width,height:source.height,numericFrames:t.getFrameNames().filter(frame=>/^\d+$/.test(String(frame))).map(Number).sort((a,b)=>a-b),portrait:t.has('portrait')?{width:t.get('portrait').width,height:t.get('portrait').height}:null};};
    return {epoch,epochIndex,definitions,textures:definitions.flatMap(unit=>[texture(unit.id),texture(unit.id+'-enemy')]),background:b.backgroundImage.texture.key,bases:{player:b.baseImages.player.texture.key,enemy:b.baseImages.enemy.texture.key},cards:ui.unitCards.map(card=>({id:card.id,texture:card.image.texture.key,frame:card.image.frame.name,width:card.image.displayWidth,height:card.image.displayHeight})),simulationSpeed:b.simulationSpeed,layout:b.gaitMetadata.animationLayoutVersion};
   },{epochIndex,epoch});
   await page.waitForTimeout(3000);
   await page.evaluate(()=>{
    const canvas=document.querySelector('canvas'),stream=canvas.captureStream(30),chunks=[];
    const mimeType=MediaRecorder.isTypeSupported('video/webm;codecs=vp9')?'video/webm;codecs=vp9':'video/webm';
    const recorder=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:4000000});recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
    window.__qaVideo={recorder,chunks,stream,mimeType};recorder.start(1000);
   });
   await page.evaluate(epoch=>{
    const b=window.__AGE_OF_MAX__.scene.getScene('BattleScene');
    b.unitsDatabase.filter(unit=>unit.epoch===epoch).forEach((definition,index)=>{for(const side of ['player','enemy']) {if(!b.spawnUnitByData(side,definition))throw new Error('Overview spawn failed '+definition.id+' '+side);const group=side==='player'?b.playerUnits:b.enemyUnits;const unit=group.getChildren().find(unit=>unit.active&&unit.getData('unitId')===definition.id);const x=side==='player'?220+index*105:1060-index*105;unit.setData('formationRow',index%3);unit.body.reset(x,500+[-7,0,7][index%3]);unit.setData('walkPhase',{previousX:x,phase:0});}});
   },epoch);
   await page.waitForTimeout(180);
   await page.screenshot({path:path.join(output,epoch+'-overview.png')});
   const epochReport={...setup,overview:epoch+'-overview.png',video:epoch+'-motion.webm',cases:[],errors};
   for(const definition of setup.definitions) {
    await page.evaluate(id=>{
     const b=window.__AGE_OF_MAX__.scene.getScene('BattleScene');
     if(window.__qaObserve)b.events.off('postupdate',window.__qaObserve);
     for(const group of [b.playerUnits,b.enemyUnits])for(const unit of group.getChildren())if(unit.active)b.recycleUnit(unit);
     for(const shot of b.projectiles.getChildren())if(shot.active)b.recycleProjectile(shot);
     const definition=b.unitsDatabase.find(unit=>unit.id===id);const gap=Math.max(34,definition.range)+120;
     const tracked=[];
     for(const side of ['player','enemy']) {if(!b.spawnUnitByData(side,definition))throw new Error('Pair spawn failed '+id+' '+side);const group=side==='player'?b.playerUnits:b.enemyUnits;const unit=group.getChildren().find(unit=>unit.active);const x=640+(side==='player'?-1:1)*gap/2;unit.setData('formationRow',1);unit.body.reset(x,500);unit.setData('walkPhase',{previousX:x,phase:0});tracked.push(unit);}
     const state={id,type:definition.type,start:b.simulationTime,frames:0,actors:tracked.map(unit=>({side:unit.getData('side'),uid:unit.getData('uid'),texture:unit.texture.key,scale:[unit.scaleX,unit.scaleY],flipX:unit.flipX,display:[unit.displayWidth,unit.displayHeight],startX:unit.x,xMin:unit.x,xMax:unit.x,walkFrames:[],attackFrames:[],hpStart:unit.getData('hp'),samples:[],damageEvents:[]})),releases:[]};
     window.__qaCase=state;
     if(!b.__qaOriginalLaunch){b.__qaOriginalLaunch=b.launchProjectile;b.launchProjectile=function(...args){const shot=this.__qaOriginalLaunch(...args);const current=window.__qaCase;if(current&&shot){const actor=current.actors.find(actor=>actor.side===args[4]);const group=args[4]==='player'?this.playerUnits:this.enemyUnits;const unit=group.getChildren().find(unit=>unit.active&&unit.getData('uid')===actor?.uid);if(unit)current.releases.push({time:this.simulationTime,side:args[4],texture:args[3],x:args[0],y:args[1],attackerX:unit.x,attackerY:unit.y,elapsed:this.simulationTime-unit.getData('lastAttackTime'),frameAtCall:Number(unit.frame.name),frameAfterPostUpdate:null});}return shot;};}
     const prevHp=tracked.map(unit=>unit.getData('hp'));
     const observe=()=>{
      state.frames++;tracked.forEach((unit,index)=>{const actor=state.actors[index],frame=Number(unit.frame.name),hp=unit.getData('hp');if(unit.active){actor.xMin=Math.min(actor.xMin,unit.x);actor.xMax=Math.max(actor.xMax,unit.x);actor.xEnd=unit.x;actor.hpEnd=hp;const frames=frame<8?actor.walkFrames:actor.attackFrames;if(!frames.includes(frame))frames.push(frame);if(state.frames%6===0)actor.samples.push({t:Math.round(b.simulationTime-state.start),x:Number(unit.x.toFixed(3)),y:unit.y,frame,hp,combat:unit.getData('inCombat')});}if(hp<prevHp[index])actor.damageEvents.push({t:Math.round(b.simulationTime-state.start),damage:prevHp[index]-hp,attackerFrame:Number(tracked[1-index].frame.name)});prevHp[index]=hp;});
      for(const release of state.releases)if(release.frameAfterPostUpdate===null){const unit=tracked.find(unit=>unit.getData('side')===release.side);release.frameAfterPostUpdate=Number(unit.frame.name);}
     };
     window.__qaObserve=observe;b.events.on('postupdate',observe);
    },definition.id);
    await page.waitForTimeout(550);
    await page.screenshot({path:path.join(output,epoch+'-'+definition.id+'-walk.png')});
    await page.waitForFunction(()=>window.__qaCase.actors.every(actor=>actor.attackFrames.length>0),null,{timeout:10000});
    await page.screenshot({path:path.join(output,epoch+'-'+definition.id+'-combat.png')});
    await page.waitForTimeout(1250);
    const observed=await page.evaluate(()=>{const b=window.__AGE_OF_MAX__.scene.getScene('BattleScene');b.events.off('postupdate',window.__qaObserve);window.__qaObserve=null;return {...window.__qaCase,end:b.simulationTime,paused:b.paused,gameOver:b.gameOver};});
    epochReport.cases.push({...observed,walkScreenshot:epoch+'-'+definition.id+'-walk.png',combatScreenshot:epoch+'-'+definition.id+'-combat.png'});
    console.log(epoch+'/'+definition.id+': '+observed.actors.map(actor=>actor.side+' walk['+actor.walkFrames.join(',')+'] attack['+actor.attackFrames.join(',')+'] dx='+(actor.xMax-actor.xMin).toFixed(1)).join(' | '));
   }
   const video=await page.evaluate(()=>new Promise(resolve=>{const video=window.__qaVideo;video.recorder.onstop=()=>{const blob=new Blob(video.chunks,{type:video.mimeType});const reader=new FileReader();reader.onload=()=>{video.stream.getTracks().forEach(track=>track.stop());resolve(reader.result.split(',')[1]);};reader.readAsDataURL(blob);};video.recorder.stop();}));
   fs.writeFileSync(path.join(output,epochReport.video),Buffer.from(video,'base64'));
   report.epochs.push(epochReport);report.errors.push(...errors.map(error=>({epoch,...error})));
   fs.writeFileSync(path.join(output,'observations.json'),JSON.stringify(report,null,2));
   await page.close();console.log('FINISHED '+epoch+'; errors='+errors.length);
  }
  report.finishedAt=new Date().toISOString();report.summary={epochs:report.epochs.length,unitTypes:report.epochs.reduce((sum,epoch)=>sum+epoch.cases.length,0),teamActors:report.epochs.reduce((sum,epoch)=>sum+epoch.cases.length*2,0),allTextures16:report.epochs.every(epoch=>epoch.textures.every(texture=>texture.width===4096&&texture.height===256&&texture.numericFrames.length===16)),allActorsMoved:report.epochs.every(epoch=>epoch.cases.every(c=>c.actors.every(actor=>actor.xMax-actor.xMin>20))),allActorsAttacked:report.epochs.every(epoch=>epoch.cases.every(c=>c.actors.every(actor=>actor.attackFrames.includes(12)))),allReleaseContacts12:report.epochs.every(epoch=>epoch.cases.every(c=>c.releases.every(release=>release.frameAfterPostUpdate===12))),errorCount:report.errors.length};
  fs.writeFileSync(path.join(output,'observations.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report.summary));
 }catch(error){report.fatal=error.stack;fs.writeFileSync(path.join(output,'observations.json'),JSON.stringify(report,null,2));throw error;}finally{await context.close();await browser.close();}
})();
