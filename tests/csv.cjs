const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const js=fs.readFileSync(__dirname+'/../frontend/app.js','utf8');
(async()=>{
 for(const seven of [false,true]){
  const buttons={},a={click(){}};
  const row=(id,c,k)=>Object.assign([id,'MK','MK',...Array(seven?7:8).fill('TRUE 9/11'),c,k],{batch:1,source:id+'.fa'});
  const all=[...Array(5000).fill(row('unknown','N/A','N/A')),row('A','TRUE','TRUE'),row('B','TRUE','FALSE'),row('C','FALSE','FALSE')];
  const ctx={seven,all,inputName:'sample.fa',Blob,URL:{createObjectURL:b=>b},setTimeout(){},
   document:{getElementById:id=>buttons[id]??={},createElement:()=>a}};
  vm.runInNewContext(js.slice(js.indexOf('const species='),js.indexOf('for(const i of order)rule'))+js.slice(js.indexOf('function csvField(')),ctx);
  for(const [id,ids] of Object.entries({csv:null,conservativeTrue:['A'],consensusTrue:['A','B'],conservativeFalse:['B','C']})){
   buttons[id].onclick();
   const lines=(await a.href.text()).trim().split('\r\n');
   assert.match(lines.shift(),/FASTA header/);
   if(ids)lines.forEach((s,i)=>assert.ok(s.includes(ids[i]+'.fa')));
   if(ids)assert.deepEqual(lines.map(s=>s.split('"')[1]),ids);
   else assert.equal(lines.length,all.length);
   console.log(a.download,lines.length);
  }
 }
})().catch(e=>{console.error(e);process.exitCode=1});
