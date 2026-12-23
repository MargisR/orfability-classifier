const fs=require('node:fs'),assert=require('node:assert/strict');
const js=fs.readFileSync(__dirname+'/../frontend/app.js','utf8');
const {readFasta,peptideBody,FASTA_LIMIT}=new Function(
 js.slice(js.indexOf('function parse('),js.indexOf('const species='))+
 js.slice(js.indexOf('const FASTA_LIMIT='),js.indexOf('run.onclick='))+
 'return {readFasta,peptideBody,FASTA_LIMIT}')();
(async()=>{
 assert.equal(FASTA_LIMIT,600000000);
 const record='>á\r\nMK\r\n',size=Buffer.byteLength(record);
 const file=new Blob([record.repeat(3)]);
 assert.deepEqual((await readFasta(file,true,[],file.size)).ranges,[[0,3]]);
 assert.deepEqual((await readFasta(file,true,[],file.size-1)).ranges,[[0,3]]);
 await assert.rejects(readFasta(file,true,[],size-1),/exceeds/);
 const skipped=[];
 const {data,ranges}=await readFasta(new Blob([record.repeat(99999),'>bad\nMX\n',record.repeat(2)]),true,skipped);
 assert.deepEqual(skipped,['bad']);
 assert.deepEqual(ranges,[[0,100000],[100000,100001]]);
 assert.deepEqual((await readFasta(new Blob([record.repeat(100000)]),true,[])).ranges,[[0,100000]]);
 assert.deepEqual(JSON.parse(await peptideBody(data).text()),Array(100001).fill('MK'));
 if(process.argv[2]){
  const original=await fs.openAsBlob(process.argv[2]);
  const result=await readFasta(original,true,[]);
  console.log(original.size,result.ranges.map(([a,b])=>b-a));
 }
 console.log('OK');
})().catch(err=>{console.error(err);process.exitCode=1});
