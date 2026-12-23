const fs=require('node:fs'),assert=require('node:assert/strict');
const js=fs.readFileSync(__dirname+'/../frontend/app.js','utf8');
const {readFasta,peptideBody,FASTA_LIMIT}=new Function(
 js.slice(js.indexOf('const aa='),js.indexOf('const species='))+
 js.slice(js.indexOf('function translate('),js.indexOf('function call('))+
 js.slice(js.indexOf('const FASTA_LIMIT='),js.indexOf('run.onclick='))+
 'return {readFasta,peptideBody,FASTA_LIMIT}')();
(async()=>{
 assert.equal(FASTA_LIMIT,600000000);
 const record='>á\r\nMK\r\n',size=Buffer.byteLength(record);
 const file=new Blob([record.repeat(3)]);
 assert.deepEqual((await readFasta([file],true,[],file.size)).ranges,[[0,1]]);
 assert.deepEqual((await readFasta([file],true,[],file.size-1)).ranges,[[0,1]]);
 await assert.rejects(readFasta([file],true,[],size-1),/exceeds/);
 const a=new File(['>first\nMK\n>repeat\nmk*\n>bad\nMX'],'one.fa');
 const b=new File(['>other\nM K\n>first\nMA'],'two.fa');
 const result=await readFasta([a,b],true,[]);
 assert.deepEqual(result.skipped,['bad']);
 assert.deepEqual(result.duplicates,[['one.fa','repeat','one.fa','first'],['two.fa','other','one.fa','first']]);
 assert.deepEqual(result.data.map(r=>r[3]),['one.fa','two.fa']);
 assert.deepEqual(JSON.parse(await peptideBody(result.data).text()),['MK','MA']);
 const retained=await readFasta([a,b],true,[],FASTA_LIMIT,false);
 assert.deepEqual(retained.duplicates,result.duplicates);
 assert.deepEqual(retained.skipped,['bad']);
 assert.deepEqual(retained.data.map(r=>r[0]),['first','repeat','other','first']);
 assert.deepEqual(JSON.parse(await peptideBody(retained.data).text()),['MK','MK','MK','MA']);
 const orfs=await readFasta([new Blob(['>a\nATGGCTTAA\n>b\nAUGGCUUAA\n>c\nATGGCCTAA'])],false,[]);
 assert.deepEqual(orfs.data.map(r=>r[2]),['MA','MA']);
 assert.equal(orfs.duplicates.length,1);
 const records=Array.from({length:100001},(_,i)=>'>id\nM'+i.toString(10).replace(/./g,d=>'ACDEFGHIKL'[d])+'\n');
 const full=new Blob([records.slice(0,100000).join('')]);
 assert.deepEqual((await readFasta([full],true,[])).ranges,[[0,100000]]);
 const large=await readFasta([full,new Blob([records[0],records[100000]])],true,[]);
 assert.deepEqual(large.ranges,[[0,100000],[100000,100001]]);
 assert.equal(large.duplicates.length,1);
 if(process.argv[2]){
  const original=await fs.openAsBlob(process.argv[2]);
  const result=await readFasta([original],true,[]);
  console.log(original.size,result.data.length,result.duplicates.length,result.skipped.length,result.ranges.map(([a,b])=>b-a));
 }
 console.log('OK');
})().catch(err=>{console.error(err);process.exitCode=1});
