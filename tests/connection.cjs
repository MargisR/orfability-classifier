const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const js=fs.readFileSync(__dirname+'/../frontend/app.js','utf8');
const code=js.slice(js.indexOf('const transientStatus='),js.indexOf('const FASTA_LIMIT='));
let now=0,steps=[],calls=[],labels=[];
const ctx=vm.createContext({
 apiBase:'',revision:1,TypeError,AbortSignal,Date:{now:()=>now},
 phaseText:{set textContent(v){labels.push(v)},get textContent(){return labels.at(-1)}},
 setTimeout(fn,ms){now+=ms;fn()},
 async fetch(url,options){
  calls.push(url);
  const next=steps.shift();
  if(next==='cancel'){ctx.revision++;throw new TypeError()}
  if(next==='offline')throw new TypeError();
  if(next==='timeout')throw new DOMException('timeout','TimeoutError');
  if(url==='/predict')assert.equal(options.body,'payload');
  const status=next||503;
  return {status,ok:status===200,json:async()=>({ready:true})};
 }
});
vm.runInContext(code,ctx);
(async()=>{
 steps=['offline','timeout',502,200];
 await ctx.waitForServer(1);
 assert.equal(labels[0],'Starting analysis server…');
 assert.deepEqual(calls,Array(4).fill('/health'));
 calls=[];steps=['offline',200,503,200,200];
 ctx.phaseText.textContent='Batch 2';
 assert.equal((await ctx.predictBatch('payload',1)).ready,true);
 assert.deepEqual(calls,['/predict','/health','/predict','/health','/predict']);
 assert.equal(labels.at(-1),'Batch 2');
 calls=[];steps=[413];
 await assert.rejects(ctx.predictBatch('payload',1),/limit/);
 assert.equal(calls.length,1);
 steps=[504,200,502,200,503];
 await assert.rejects(ctx.predictBatch('payload',1),/two retries/);
 const start=now;
 await assert.rejects(ctx.waitForServer(1),/90 seconds/);
 assert.equal(now-start,90000);
 calls=[];steps=['cancel'];
 await ctx.predictBatch('payload',1);
 assert.deepEqual(calls,['/predict']);
 console.log('OK: startup, retries, permanent errors, timeout and cancellation');
})().catch(e=>{console.error(e);process.exitCode=1});
