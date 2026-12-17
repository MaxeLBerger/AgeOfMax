/** Repeatable isolated static QA. Commands execute with argv arrays, never a shell. */
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const qa=path.dirname(fileURLToPath(import.meta.url)),stage=path.resolve(qa,'../../..'),root=path.resolve(stage,'../../../../..');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const forward=s=>s.replaceAll('\\','/');
const initialBytes=await fs.readFile(path.join(stage,'runtime-assets-manifest.json')),manifest=JSON.parse(initialBytes);
if(manifest.stage!==stage||manifest.root!==root||manifest.status!=='prepared_not_promoted')throw Error('Wrong isolated runtime manifest');
const bound={...manifest.stagedTreeHashes,...manifest.generatedFileHashes,'manifest.json':manifest.codeManifestSha256,'runtime-assets-manifest.json':hash(initialBytes)};
for(const[name,r]of Object.entries(manifest.assets))bound['public/assets/reborn/'+name]=r.sha256;
const prefix=forward(path.relative(root,stage))+'/';
for(const[name,digest]of Object.entries(manifest.inputHashes))if(name.startsWith(prefix))bound[name.slice(prefix.length)]=digest;
for(const[name,expected]of Object.entries(bound))if(hash(await fs.readFile(path.join(stage,name)))!==expected)throw Error('Run assembler again before QA; stale bound file: '+name);
const attempts=(await fs.readdir(qa)).filter(name=>/^attempt-\d+$/.test(name)).map(name=>Number(name.slice(8)));
const number=Math.max(0,...attempts)+1,attempt=path.join(qa,'attempt-'+String(number).padStart(2,'0'));
await fs.mkdir(attempt);
const startedAt=new Date().toISOString();
await fs.writeFile(path.join(attempt,'runtime-assets-manifest.snapshot.json'),initialBytes);
const bin=name=>path.join(root,'node_modules',name);
const logRelative=forward(path.relative(stage,attempt));
const jobs=[
 {key:'unit',argv:[bin('jest/bin/jest.js'),'--config','qa-snapshots/jest.config.js','--rootDir',stage,'--runInBand','--cacheDirectory','.cache/jest','--json','--outputFile',logRelative+'/unit-results.json']},
 {key:'types-source',argv:[bin('typescript/bin/tsc'),'-p','tsconfig.json','--noEmit']},
 {key:'types-qa',argv:[bin('typescript/bin/tsc'),'-p','tsconfig.qa.json','--noEmit']},
 {key:'lint',argv:[bin('eslint/bin/eslint.js'),'src','--ext','.ts','--config','qa-snapshots/eslint.config.cjs','--no-eslintrc','--resolve-plugins-relative-to',root,'--max-warnings','0']},
 {key:'production-build',argv:[bin('vite/bin/vite.js'),'build','--config','vite.config.ts']},
];
const quote=s=>"'"+s.replaceAll("'","''")+"'";
const commands=await Promise.all(jobs.map(async job=>{
 const logFile=path.join(attempt,job.key+'.log'),log=await fs.open(logFile,'wx'),start=Date.now();let result;
 try{result=await new Promise(resolve=>{const child=spawn(process.execPath,job.argv,{cwd:stage,windowsHide:true,stdio:['ignore',log.fd,log.fd]});child.on('error',error=>resolve({exitCode:null,error:error.message}));child.on('exit',(code,signal)=>resolve({exitCode:code,signal}));});}finally{await log.close();}
 return {key:job.key,executable:process.execPath,args:job.argv,commandLine:'& '+[process.execPath,...job.argv].map(quote).join(' '),cwd:stage,...result,durationMs:Date.now()-start,logFile,logSha256:hash(await fs.readFile(logFile))};
}));
const changes=[];for(const[file,expected]of Object.entries(bound)){let actual;try{actual=hash(await fs.readFile(path.join(stage,file)));}catch(error){actual=error.code;}if(actual!==expected)changes.push({file,expected,actual});}
const afterBytes=await fs.readFile(path.join(stage,'runtime-assets-manifest.json'));
let unit={available:false};
try{const data=JSON.parse(await fs.readFile(path.join(attempt,'unit-results.json'),'utf8'));unit={available:true,passed:data.numPassedTests,failed:data.numFailedTests,total:data.numTotalTests,suites:data.numTotalTestSuites,allTestFilesUnderStage:data.testResults.every(test=>path.resolve(test.name).startsWith(path.join(stage,'src')+path.sep)),testFiles:data.testResults.map(test=>test.name),failures:data.testResults.flatMap(test=>test.assertionResults.filter(a=>a.status==='failed').map(a=>({file:test.name,title:a.fullName,messages:a.failureMessages})))};}catch(error){unit.error=error.message;}
async function walk(dir){const files=[];for(const entry of await fs.readdir(dir,{withFileTypes:true})){const file=path.join(dir,entry.name);if(entry.isDirectory())files.push(...await walk(file));else if(entry.isFile())files.push(file);else throw Error('Unexpected build entry');}return files;}
const files={};let buildError;
try{for(const file of await walk(path.join(stage,'dist'))){const bytes=await fs.readFile(file);files[forward(path.relative(path.join(stage,'dist'),file))]={sha256:hash(bytes),bytes:bytes.length};}}catch(error){buildError=error.message;}
const mismatches=Object.entries(manifest.assets).filter(([name,record])=>files['assets/reborn/'+name]?.sha256!==record.sha256).map(([name])=>name);
const build={passed:commands.find(c=>c.key==='production-build').exitCode===0&&!buildError&&Object.keys(files).length===74&&Object.keys(manifest.assets).length===72&&mismatches.length===0&&!!files['index.html']&&Object.keys(files).filter(f=>f.startsWith('assets/')&&f.endsWith('.js')).length===1,fileCount:Object.keys(files).length,runtimeAssetCount:Object.keys(manifest.assets).length,totalBytes:Object.values(files).reduce((n,f)=>n+f.bytes,0),runtimeMismatches:mismatches,files,error:buildError};
const report={version:1,status:commands.every(c=>c.exitCode===0)&&changes.length===0&&unit.available&&unit.failed===0&&unit.allTestFilesUnderStage&&build.passed?'passed':'failed',attempt:number,startedAt,completedAt:new Date().toISOString(),scope:'Actual static checks against isolated16frame Stage. Root records browser and real-play checks separately.',stage,runner:{file:fileURLToPath(import.meta.url),sha256:hash(await fs.readFile(fileURLToPath(import.meta.url)))},runtimeManifestSha256Before:hash(initialBytes),runtimeManifestSha256After:hash(afterBytes),stageBoundFileHashes:bound,boundFilesUnchanged:changes.length===0,changedBoundFiles:changes,sourceTreeHash:hash(JSON.stringify(manifest.stagedTreeHashes)),commands,unit,build};
await fs.writeFile(path.join(attempt,'static-qa.json'),JSON.stringify(report,null,2));await fs.writeFile(path.join(qa,'static-qa.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify({status:report.status,attempt:number,unit:unit.passed+'/'+unit.total,boundFilesUnchanged:report.boundFilesUnchanged,buildFiles:build.fileCount,buildBytes:build.totalBytes,report:path.join(qa,'static-qa.json'),commands:commands.map(c=>({key:c.key,exitCode:c.exitCode})),failures:unit.failures},null,2));
if(report.status!=='passed')process.exitCode=1;