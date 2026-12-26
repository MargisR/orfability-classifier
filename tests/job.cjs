const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const js=fs.readFileSync(__dirname+'/../frontend/app.js','utf8');
const code=js.slice(js.indexOf('const transientStatus='),js.indexOf('const FASTA_LIMIT='));
let calls,state,votesFor;
const species=['Scer','Hsap'];
const ctx=vm.createContext({
 apiBase:'',revision:1,TypeError,AbortSignal,Date,species,
 crypto:{randomUUID:()=>'job-1'},
 phaseText:{textContent:''},
 setTimeout(fn){fn()},
 peptideBody:part=>JSON.stringify(part.map(r=>r[2])),
 async fetch(url,options={}){
  calls.push([options.method||'GET',url,options.body?JSON.parse(options.body).length:0]);
  const reply=(status,body)=>({status,ok:status===200,json:async()=>body});
  if(url.includes('/votes?')){
   const q=new URLSearchParams(url.split('?')[1]),a=+q.get('start'),b=+q.get('end');
   return reply(200,{normalization:'orfability-56-v3',...Object.fromEntries(species.map(sp=>[sp,votesFor.slice(a,b)]))});
  }
  if(url==='/jobs/job-1')return reply(200,state.shift());
  return reply(200,{state:url.endsWith('/run')?'running':'uploading',species_done:0,species_total:2});
 }
});
vm.runInContext(code,ctx);
(async()=>{
 const data=Array.from({length:12001},(_,i)=>['id'+i,'x','M'+'ACDEFGHIKL'[i%10].repeat(1+i%7),'a.fa']);
 votesFor=data.map((_,i)=>i%12);
 calls=[];state=[{state:'running',species_done:1,species_total:2},{state:'done',species_done:2,species_total:2}];
 const seen=[];
 const votes=await ctx.classifyJob(data,1,(label,pct)=>seen.push(pct));
 assert.deepEqual(calls.filter(c=>c[1].includes('/sequences')).map(c=>c[2]),[5000,5000,2001]);
 assert.deepEqual(calls.filter(c=>c[1].includes('/sequences')).map(c=>c[1].split('index=')[1]),['0','1','2']);
 assert.equal(calls[0][1],'/jobs?id=job-1');
 assert.deepEqual([...votes.Hsap],votesFor);assert.deepEqual([...votes.Scer],votesFor);
 assert.ok(seen.every((p,i)=>!i||p>=seen[i-1])&&seen.at(-1)<=100,'progress only moves forward');
 // A failed job surfaces its message; the unique limit is checked before any upload.
 calls=[];state=[{state:'error',error:'Classification failed. Retry the analysis.'}];
 await assert.rejects(ctx.classifyJob(data,1,()=>{}),/Classification failed/);
 vm.runInContext('serverInfo={max_unique:10}',ctx);
 calls=[];
 await assert.rejects(ctx.classifyJob(data,1,()=>{}),/server limit is 10/);
 assert.equal(calls.length,0);
 console.log('OK: job chunks, order, polling, votes pages, failure and limit');
})().catch(e=>{console.error(e);process.exitCode=1});
