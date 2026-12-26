const localMode=['localhost','127.0.0.1'].includes(location.hostname);
const seven=localMode&&location.port==='3007';
if(seven){
 document.title+=' | Local 7';
 document.querySelector('h1').textContent+=' · Local 7';
 document.querySelectorAll('.nSpecies').forEach(el=>el.textContent=el.textContent==='eight'?'seven':'7');
 document.getElementById('humanSpecies').remove();
}
// The Fly app serves the page and the API on one origin (fly.dev or a custom domain such as orfability.margis.dev).
// Only the old static copies on Surge and Vercel call the Fly API across origins.
const staticHost=/\.(surge\.sh|vercel\.app)$/.test(location.hostname);
const apiBase=localMode?'http://127.0.0.1:'+(seven?'8767':'8765'):staticHost?'https://orfability-1c5d6e54ad.fly.dev':'';
if(localMode){
 document.getElementById('privacy').textContent='Local analysis · Sequences are processed on this computer.';
 document.getElementById('method').querySelector('p').textContent='The local API processes peptides on this computer.';
}

const aa='ACDEFGHIKLMNPQRSTVWY',bases='TCAG',code='FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG';
function parse(s,pep,skipped=[]){
 const records=[];
 if(!s.trimStart().startsWith('>'))throw Error('Provide FASTA records beginning with >.');
 for(const match of s.trimStart().matchAll(/^>([^\r\n]*)((?:\r?\n(?!>)[^\r\n]*)*)/gm)){
  const id=match[1].trim(),original=match[2].replace(/\s/g,'').toUpperCase();
  const v=pep?original.replace(/\*$/,''):original.replaceAll('U','T');
  if(id && pep && v.includes('X') && /^[ACDEFGHIKLMNPQRSTVWYX]+$/.test(v)){
   skipped.push(id.split(/\s/,1)[0]);
   continue;
  }
  if(!id||!v||!(pep?/^[ACDEFGHIKLMNPQRSTVWY]+$/:/^[ACGT]+$/).test(v))
   throw Error('Invalid FASTA record: '+id);
  records.push([id,v,original]);
 }
 return records;
}
const species=['Scer','Anig','Cele','Dmel','Atha','Osat','Drer','Hsap'];
if(seven)species.pop();
const nSpecies=species.length,majorityIndex=3+nSpecies;
function translate(s,id){
 const fail=()=>{throw Error('Incomplete or invalid ORF: '+id+' · Expected ATG/AUG, full codons and one terminal stop.')};
 if(s.length<6||s.length%3||!s.startsWith('ATG'))fail();
 let p='';
 for(let i=0;i<s.length;i+=3){
 let c=code[16*bases.indexOf(s[i])+4*bases.indexOf(s[i+1])+bases.indexOf(s[i+2])];
 if((c==='*')!==(i===s.length-3))fail();
 if(c!=='*')p+=c;
 }return p
}
function call(v){return Number.isInteger(v)&&v>=0&&v<=11?(v>=6?'TRUE':'FALSE'):'N/A'}
const voteLabels=Array.from({length:12},(_,v)=>call(v)+' '+v+'/11');
function assemble(data,votes){
 for(let sp of species)if(!Array.isArray(votes[sp])||votes[sp].length!==data.length)votes[sp]=null;
 return data.map(([id,s,p],i)=>{
  const cells=species.map(sp=>{let v=votes[sp]?.[i];return voteLabels[v]??'N/A'});
  const yes=cells.filter(c=>c.startsWith('TRUE')).length;
  const no=cells.filter(c=>c.startsWith('FALSE')).length;
  const majority=yes>=5?'TRUE':no>nSpecies-5?'FALSE':'N/A';
  const strict=no>0?'FALSE':yes===nSpecies?'TRUE':'N/A';
  return [id,s,p,...cells,majority,strict]
 })
}
const columns=['FASTA header','Input sequence','Peptide',...species,'Majority','Strict'];
const order=[majorityIndex,majorityIndex+1,...species.map((_,i)=>3+i)];
const displayOrder=[0,2,...order,1];
const headers=displayOrder.map(i=>columns[i]);
for(const i of order)rule.add(new Option(columns[i],String(i)));
function summarize(data,index){
 const series=[new Map(),new Map()],n=[0,0,0];
 let max=0;
 for(const r of data){
  let k=r[index].startsWith('TRUE')?0:r[index].startsWith('FALSE')?1:2;
  n[k]++;
  if(k===2)continue;
  const len=r[2].length;max=Math.max(max,len);
  series[k].set(len,(series[k].get(len)||0)+1)
 }
 return {series,n,max}
}
function overviewDraw(){
 counts.replaceChildren();
 totalRecords.textContent='Total sequences: '+all.length.toLocaleString()+' · '+nSpecies+' species · 11 models per species';
 for(const i of order){
  const tr=counts.insertRow(),{n}=summarize(all,i);
  for(const filter of csvFilters){
   if(filter.index!==i)continue;
   const count=n[filter.value==='TRUE'?0:1];
   const button=document.getElementById(filter.id);
   button.textContent=columns[i]+' '+filter.value+' ('+count.toLocaleString()+') ↓';
   button.disabled=count===0;
  }
  [columns[i]+(i===majorityIndex?' (≥5/'+nSpecies+')':i===majorityIndex+1?' ('+nSpecies+'/'+nSpecies+')':''),all.length,...n].forEach(v=>tr.insertCell().textContent=v.toLocaleString())
 }
 rule.selectedIndex=0;measure.selectedIndex=0;resetRange()
}
function resetRange(){
 aaMin.value=1;aaMax.value=all.reduce((m,r)=>Math.max(m,r[2].length),1);chart()
}
function chart(){
 const lo=aaMin.valueAsNumber,hi=aaMax.valueAsNumber;
 const valid=Number.isSafeInteger(lo)&&Number.isSafeInteger(hi)&&lo>=1&&hi>=lo;
 png.disabled=!valid;plot.hidden=!valid;plot.style.display=valid?'block':'none';
 if(!valid){plotNote.textContent='Enter whole numbers with 1 ≤ minimum ≤ maximum.';return}
 const span=hi-lo+1;
 const idx=Number(rule.value),{series,n,max}=summarize(all,idx),pct=measure.selectedIndex===1;
 const w=Math.max(560,plot.clientWidth),h=365,L=76,R=w-20,B=h-55,T=76;
 plot.width=w*2;plot.height=h*2;
 const c=plot.getContext('2d');c.scale(2,2);
 c.fillStyle='#ffffff';c.fillRect(0,0,w,h);
 function label(t,x,y,align='center',color='#243041',size=13){
  c.fillStyle=color;c.font='500 '+size+'px system-ui';c.textAlign=align;c.fillText(t,x,y)
 }
 const colors=['#005be0','#d51222'];
 label(columns[idx]+' · Peptide length distribution · '+lo+'–'+hi+' aa',w/2,21,'center','#101827',16);
 for(let k=0;k<2;k++){
  const x=w/2-145+155*k;c.fillStyle=colors[k];c.fillRect(x,39,12,12);
  label((k?'FALSE':'TRUE')+' (n = '+n[k]+')',x+18,50,'left',colors[k])
 }
 plotNote.textContent=n[2]+' unresolved sequences excluded.';
 if(!max){label('No classified sequences for this selection.',w/2,h/2);return}
 let shown=0;const step=Math.ceil(span/Math.max(50,Math.floor((R-L)/10))),bins=Math.ceil(span/step),dx=(R-L)/bins;
 const bars=series.map((m,k)=>{
  let a=Array(bins).fill(0);
  for(const [len,num] of m)if(len>=lo&&len<=hi){a[Math.floor((len-lo)/step)]+=num;shown+=num}
  return a.map(v=>pct&&n[k]?100*v/n[k]:v)
 });
 const peak=Math.max(0.01,...bars[0],...bars[1]),tick=pct?Math.ceil(peak*20)/100:Math.max(1,Math.ceil(peak/5)),top=tick*5;
 for(let j=0;j<=5;j++){
  const y=B-j*(B-T)/5;c.fillStyle='#dee4eb';c.fillRect(L,y,R-L,1);
  label(+((j*tick).toFixed(2)),L-8,y+4,'right')
 }
 const stride=Math.ceil((step===1?38:78)/dx);
 for(let i=0;i<bins;i++){
  const x=L+i*dx;
  for(let k=0;k<2;k++){
   let height=bars[k][i]*(B-T)/top;
   c.fillStyle=colors[k];c.fillRect(x+dx*(.08+.44*k),B-height,dx*.4,height)
  }
  if(i===bins-1||i%stride===0&&bins-1-i>=stride)label(step===1?lo+i:(i*step+lo)+'–'+Math.min(hi,lo+(i+1)*step-1),Math.max(L+10,Math.min(R-22,x+dx/2)),B+19)
 }
 c.fillStyle='#536477';c.fillRect(L,T,1,B-T);c.fillRect(L,B,R-L,1);
 label('Peptide length (aa)',(L+R)/2,h-8);
 c.save();c.translate(16,(B+T)/2);c.rotate(-Math.PI/2);label(pct?'Frequency within class (%)':'Abundance (sequences)',0,0);c.restore();
 if(!shown)label('No classified peptides in this range.',w/2,h/2);plotNote.textContent='Showing '+shown+' of '+(n[0]+n[1])+' classified sequences. Bin width: '+step+' aa. '+n[2]+' unresolved sequences excluded.'+(pct?' Percentages use the full total for each class.':'')
}
rule.onchange=measure.onchange=chart;
aaMin.oninput=aaMax.oninput=chart;
fullAA.onclick=resetRange;
shortAA.onclick=()=>{aaMin.value=1;aaMax.value=50;chart()};
window.addEventListener('resize',()=>{if(!overview.hidden)chart()});

let inputName='';
document.getElementById('summaryPNG').onclick=()=>{
 const table=document.getElementById('summaryTable');
 const rows=Array.from(table.rows,r=>Array.from(r.cells,c=>c.textContent));
 const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
 const title=inputName||'Pasted FASTA';
 ctx.font='600 17px system-ui';
 const lines=[''];
 for(const ch of title){
   if(ctx.measureText(lines.at(-1)+ch).width>908)lines.push('');
   lines[lines.length-1]+=ch;
 }
 const y0=118+lines.length*24,end=y0+rows.length*44;
 canvas.width=1960;canvas.height=(end+70)*2;ctx.scale(2,2);
 const rect=(color,y,height)=>{ctx.fillStyle=color;ctx.fillRect(0,y,980,height)};
 function text(value,x,y,font,color='#172539',align='left'){
   ctx.fillStyle=color;ctx.font=font+'px system-ui';ctx.textAlign=align;ctx.fillText(value,x,y)
 }
 rect('#ffffff',0,end+70);rect('#fc671b',0,6);
 text('Classification summary',36,49,'700 28');
 text('ORFability Classifier',944,47,'700 17','#a63c00','right');
 lines.forEach((v,i)=>text(v,36,80+i*24,'600 17'));
 text(totalRecords.textContent,36,y0-18,'400 15','#475569');
 rows.forEach((row,i)=>{
   const y=y0+i*44;
   rect(!i?'#152235':i<=2?'#fff2e5':i%2?'#f2f5f9':'#ffffff',y,44);
   row.forEach((value,k)=>text(value,[36,490,644,798,944][k],y+28,i<=2?'700 17':'500 17',
    !i?'#ffffff':k===2?'#005be0':k===3?'#d51222':'#172539',k?'right':'left'))
 });
 rect('#cbd5e1',end,1);
 text(table.parentElement.nextElementSibling.textContent,36,end+39,'400 15','#475569');
 const link=document.createElement('a');
 const stem=inputName.replace(/\.[^.]+$/,'')||'ORFability';
 link.download=stem+(seven?'_7_species':'')+'_Classification_summary.png';
 link.href=canvas.toDataURL('image/png');link.click()
};
png.onclick=()=>{const a=document.createElement('a');a.download='ORFability_'+(seven?'7_species_':'')+columns[Number(rule.value)]+'_'+aaMin.value+'-'+aaMax.value+'aa_'+(measure.selectedIndex?'frequency':'abundance')+'.png';a.href=plot.toDataURL();a.click()};

let all=[],page=0,revision=0;
const timerPanel=document.getElementById('analysisTime'),phaseText=document.getElementById('phase'),clockText=document.getElementById('elapsed'),track=document.getElementById('timeTrack'),fillBar=document.getElementById('timeFill');
let tickId,startedAt,expectedMs=0,previousRun=null;
function elapsedTime(){
 const ms=performance.now()-startedAt,seconds=Math.floor(ms/1000);
 const clock=Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
 clockText.textContent='Elapsed '+clock;
 if(expectedMs){
  const pct=Math.min(95,Math.floor(100*ms/expectedMs));
  fillBar.style.width=pct+'%';track.setAttribute('aria-valuenow',pct);
  clockText.textContent+=' · Estimated '+pct+'%';
 }
 return ms
}
function startTimer(){
 startedAt=performance.now();expectedMs=0;timerPanel.hidden=false;
 phaseText.textContent='Reading FASTA…';track.className='busy';
 track.removeAttribute('aria-valuenow');fillBar.style.width='';
 elapsedTime();tickId=setInterval(elapsedTime,250)
}
function endTimer(success){
 clearInterval(tickId);expectedMs=0;const ms=elapsedTime();
 track.className='';track.hidden=!success;
 phaseText.textContent=success?'Analysis complete · 100%':'Analysis stopped';
 if(success){fillBar.style.width='100%';track.setAttribute('aria-valuenow','100')}
 return ms
}
let prepared=null,selectedFiles=[];
const panel=document.getElementById('reviewPanel'),dupButton=document.getElementById('duplicatesCsv');
function reset(){
 prepared=null;panel.hidden=true;dupButton.onclick=null;run.textContent='Review sequences →';
 clearInterval(tickId);timerPanel.hidden=true;revision++;overview.hidden=results.hidden=true;msg.textContent='';all=[]}
document.oninput=e=>{if(!overview.contains(e.target))reset()};
typeIn.onchange=()=>{reset();seq.placeholder=typeIn.selectedIndex?'>peptide_01\nMKTAYIAKQRQISFVK':'>orf_01\nATGGCTGAAGGTTTCTAA';hint.textContent=typeIn.selectedIndex?'One peptide per FASTA record.':'One complete ORF per record, including the stop codon.'}
typeIn.onchange();
function readFile(f){readFiles([f])}
function readFiles(files){
 if(!files.length)return;
 selectedFiles=Array.from(files);
 reset();
 seq.value='';
 file.value='';
 inputName=selectedFiles.length===1?selectedFiles[0].name:selectedFiles.length+' FASTA files';
 filename.textContent=selectedFiles.map(f=>f.name).join(' · ');
}
file.onchange=()=>readFiles(file.files);
drop.ondragover=e=>e.preventDefault();
drop.ondrop=e=>{e.preventDefault();readFiles(e.dataTransfer.files)};
seq.oninput=()=>{selectedFiles=[];inputName='';filename.textContent='Choose FASTA files or drop them here'};
sample.onclick=()=>{const example=typeIn.selectedIndex?'>Seq1\nMKRRPW\n>Seq2\nMRMPIRLWKR\n>Seq3\nMLGTRKRRLI\n>Seq4\nMRLKLC\n>Seq5\nMEESENADS':'>orf_01\nATGGCTGAAGGTTTCTAA\n>orf_02\nAUGGUAGCUUUUGAAUGA';readFile(new File([example],'Example.fasta'))};
let sortIndex=-1,sortSign=1;
const naturalOrder=new Intl.Collator('en',{numeric:true,sensitivity:'base'});
const sortHeads=headers.map((name,pos)=>{
 const th=document.createElement('th'),button=document.createElement('button');
 th.scope='col';button.type='button';button.textContent=name;
 button.onclick=()=>{
  const col=displayOrder[pos];
  sortSign=sortIndex===col?-sortSign:1;sortIndex=col;
  all.sort((a,b)=>{
   const x=a[col],y=b[col];
   if(x===y)return 0;
   if(col>=3&&(x==='N/A'||y==='N/A'))return x==='N/A'?1:-1;
   return sortSign*naturalOrder.compare(x,y)
  });
  page=0;updateSort();draw()
 };
 th.appendChild(button);head.appendChild(th);return th
});
function updateSort(){
 sortHeads.forEach((th,pos)=>{
  const active=displayOrder[pos]===sortIndex;
  if(active)th.setAttribute('aria-sort',sortSign===1?'ascending':'descending');
  else th.removeAttribute('aria-sort');
  th.firstChild.title='Sort '+headers[pos]+(active&&sortSign===1?' descending':' ascending')
 })
}
updateSort();
function draw(){
 rows.replaceChildren();
 for(let a of all.slice(page*100,page*100+100)){
 let tr=rows.insertRow();displayOrder.forEach(i=>{let v=a[i],c=tr.insertCell();c.textContent=v;if(i>=3)c.className=v.startsWith('TRUE')?'yes':v.startsWith('FALSE')?'no':''})}
 pg.textContent='Page '+(page+1)+' of '+Math.ceil(all.length/100);prev.disabled=page===0;next.disabled=(page+1)*100>=all.length
}
prev.onclick=()=>{page--;draw()};next.onclick=()=>{page++;draw()};
const transientStatus=new Set([408,502,503,504]);
let serverInfo={};
const retryDelay=ms=>new Promise(resolve=>setTimeout(resolve,ms));

async function waitForServer(rev){
 const deadline=Date.now()+90000;
 phaseText.textContent='Starting analysis server…';
 while(rev===revision && Date.now()<deadline){
  try{
   const res=await fetch(apiBase+'/health',{
    cache:'no-store',signal:AbortSignal.timeout(Math.max(1,Math.min(10000,deadline-Date.now())))
   });
   if(res.ok){
    serverInfo=await res.json();
    if(serverInfo.ready===true)return;
   }else if(!transientStatus.has(res.status)){
    throw Error('Server readiness check failed (HTTP '+res.status+').');
   }
  }catch(error){
   if(!(error instanceof TypeError) && error.name!=='TimeoutError')throw error;
  }
  if(rev!==revision)return;
  await retryDelay(Math.min(3000,Math.max(0,deadline-Date.now())));
 }
 if(rev===revision)throw Error('Analysis server unavailable after 90 seconds. Please try again later.');
}

// Retries connection failures and 408/502/503/504 twice, waiting for the server between attempts.
async function callApi(path,init,rev){
 const label=phaseText.textContent;
 for(let attempt=0;attempt<=2;attempt++){
  if(rev!==revision)return;
  if(attempt){
   phaseText.textContent='Retrying connection ('+attempt+'/2)…';
   await retryDelay(3000*attempt);
   if(rev!==revision)return;
   await waitForServer(rev);
   if(rev!==revision)return;
   phaseText.textContent=label;
  }
  try{
   const res=await fetch(apiBase+path,init);
   if(res.ok)return await res.json();
   if(!transientStatus.has(res.status)){
    let detail='';
    try{detail=(await res.json()).error||''}catch{}
    throw Error(detail||(res.status===413?'Batch exceeds the server limit.':'Engine error (HTTP '+res.status+').'));
   }
   if(attempt===2)throw Error('Server unavailable after two retries (HTTP '+res.status+').');
  }catch(error){
   if(!(error instanceof TypeError))throw error;
   if(attempt===2)throw Error('Connection unavailable after two retries. Please try again later.');
  }
 }
}

function predictBatch(body,rev){return callApi('/predict',{method:'POST',headers:{'Content-Type':'application/json'},body},rev)}

// One background job per analysis: the whole input is uploaded in chunks and normalized as one table.
const CHUNK_SIZE=5000,CHUNK_BYTES=8_000_000,VOTES_PAGE=100_000;
async function classifyJob(data,rev,progress){
 const unique=new Set(data.map(r=>r[2])).size;
 if(serverInfo.max_unique&&unique>serverInfo.max_unique)
  throw Error('The input has '+unique.toLocaleString()+' unique sequences. The server limit is '+serverInfo.max_unique.toLocaleString()+'.');
 const id=crypto.randomUUID(),base='/jobs/'+id,json={'Content-Type':'application/json'};
 if(!await callApi('/jobs?id='+id,{method:'POST'},rev))return;
 for(let i=0,k=0;i<data.length;k++){
  let j=i,bytes=0;
  while(j<data.length&&j-i<CHUNK_SIZE&&(j===i||bytes+data[j][2].length+3<=CHUNK_BYTES))bytes+=data[j++][2].length+3;
  progress('Uploading and computing descriptors · '+i.toLocaleString()+' of '+data.length.toLocaleString()+' sequences',70*i/data.length);
  if(!await callApi(base+'/sequences?index='+k,{method:'POST',headers:json,body:peptideBody(data.slice(i,j))},rev))return;
  i=j;
 }
 let status=await callApi(base+'/run',{method:'POST'},rev);
 while(status&&status.state==='running'){
  progress('Classifying '+data.length.toLocaleString()+' sequences · '+status.species_done+' of '+status.species_total+' species complete',70+30*status.species_done/status.species_total);
  await retryDelay(2000);
  if(rev!==revision)return;
  status=await callApi(base,{cache:'no-store'},rev);
 }
 if(!status)return;
 if(status.state!=='done')throw Error(status.error||'Classification failed. Retry the analysis.');
 const votes={};
 for(const sp of species)votes[sp]=[];
 for(let i=0;i<data.length;i+=VOTES_PAGE){
  const part=await callApi(base+'/votes?start='+i+'&end='+Math.min(data.length,i+VOTES_PAGE),{cache:'no-store'},rev);
  if(!part)return;
  if(part.normalization!=='input-minmax-v1')throw Error('Incompatible server version. Refresh and retry.');
  for(const sp of species){
   if(!Array.isArray(part[sp]))throw Error('Incomplete response from the classifier.');
   for(const v of part[sp])votes[sp].push(v);
  }
 }
 return votes;
}

const FASTA_LIMIT=600_000_000;
// Find the last header starting at or before the byte limit, without decoding the entire file.
async function recordEnd(blob,start,limit){
 const stop=start+limit;
 if(stop>=blob.size)return blob.size;
 for(let end=stop;end>start;){
  const from=Math.max(start,end-65536);
  const bytes=new Uint8Array(await blob.slice(from,end+1).arrayBuffer());
  for(let i=bytes.length-1;i>0;i--)
   if(bytes[i]===62 && bytes[i-1]===10)return from+i;
  end=from;
 }
 return start;
}
async function readFasta(files,pep,skipped,limit=FASTA_LIMIT,remove=true){
 const data=[];
 const seen=new Map(),duplicates=[];
 for(const blob of files){
 const source=blob.name||'Pasted FASTA';
 if(!blob.size)throw Error(source+': Empty FASTA file.');
 try{
 for(let start=0;start<blob.size;){
  const end=await recordEnd(blob,start,limit);
  if(end===start)throw Error('One FASTA record exceeds 600 MB or the file lacks FASTA headers.');
  // Smaller reads avoid browser string limits. They never define normalization groups.
  while(start<end){
   let size=Math.min(16_000_000,end-start),next;
   while(!(next=await recordEnd(blob.slice(start,end),0,size)))size=Math.min(size*2,end-start);
   const text=await blob.slice(start,start+next).text();
   for(const [id,v,original] of parse(text,pep,skipped)){
    const kept=seen.get(v);
    if(kept!==undefined){
     duplicates.push([source,id,data[kept][3],data[kept][0]]);
     if(remove)continue;
    }
    const peptide=pep?v:translate(v,id);
    if(kept===undefined)seen.set(v,data.length);
    data.push([id,original,peptide,source]);
   }
   start+=next;
  }
 }
 }catch(error){throw Error(source+': '+error.message)}
 }
 if(!data.length)throw Error('No valid peptides. All records contain X (unknown amino acid).');
 // All files are classified together and normalized as one table.
 return {ranges:[[0,data.length]],data,duplicates,skipped,remove};
}
function peptideBody(part){
 const chunks=['['];
 for(let i=0;i<part.length;i+=8192){
  if(i)chunks.push(',');
  chunks.push(part.slice(i,i+8192).map(row=>JSON.stringify(row[2])).join(','));
 }
 chunks.push(']');
 return new Blob(chunks,{type:'application/json'});
}
function reviewSequences(result){
 const {data,duplicates,skipped,remove}=result;
 const label=remove?' unique sequences':' sequences';
 const count=n=>n.toLocaleString('en-US');
 document.getElementById('reviewStats').textContent=[
  count(data.length+(remove?duplicates.length:0)+skipped.length)+' input records',
  count(duplicates.length)+(remove?' duplicates removed':' duplicates retained'),
  count(skipped.length)+' skipped (X)',
  count(data.length)+label+' to classify'
 ].join(' · ');
 document.getElementById('reviewNote').textContent=(remove?'Only the first occurrence across all files will be classified.':'All valid records will be classified, including duplicates.')+' No data has been sent yet.';
 dupButton.hidden=!duplicates.length;
 dupButton.onclick=()=>downloadDuplicates(duplicates);
 panel.hidden=false;
 run.textContent='Classify '+count(data.length)+label+' →';
}
function downloadDuplicates(rows){
 const chunks=['\ufeff"Duplicate file","Duplicate header","First file","First header"\r\n'];
 for(let i=0;i<rows.length;i+=5000)chunks.push(rows.slice(i,i+5000).map(row=>row.map(csvField).join(',')).join('\r\n')+'\r\n');
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob(chunks,{type:'text/csv'}));
 link.download='ORFability_duplicates.csv';
 link.click();
 setTimeout(()=>URL.revokeObjectURL(link.href),3000);
}
run.onclick=async()=>{
 if(!prepared){
  reset();
  const current=revision;
  run.disabled=true;run.textContent='Checking sequences…';
  try{
   const files=selectedFiles.length?selectedFiles:[new Blob([seq.value])];
   const result=await readFasta(files,typeIn.selectedIndex,[],FASTA_LIMIT,document.getElementById('removeDuplicates').checked);
   if(current!==revision)return;
   prepared=result;
   reviewSequences(result);
  }catch(error){
   if(current===revision){msg.textContent=error.message;run.textContent='Review sequences →'}
  }finally{run.disabled=false}
  return;
 }
 const {data,skipped,remove}=prepared;
 prepared=null;
 document.getElementById('reviewNote').textContent=remove?'Only the first occurrence of each sequence was retained.':'All valid records were retained, including duplicates.';
 run.textContent='Classify sequences →';
 let rev=revision;run.disabled=true;track.hidden=false;startTimer();
 try{
 await new Promise(resolve=>setTimeout(resolve,35));if(rev!==revision)return;
 let pep=typeIn.selectedIndex;
 if(rev!==revision)return;
 const warning=skipped.length?'Skipped '+skipped.length+' peptides containing X (unknown amino acid): '+skipped.slice(0,10).join(', ')+(skipped.length>10?'…':'.'):'';
 if(warning)msg.textContent=warning;
 await waitForServer(rev);
 if(rev!==revision)return;
 const progress=(label,pct)=>{
  phaseText.textContent=label;
  track.className='';fillBar.style.width=Math.floor(pct)+'%';track.setAttribute('aria-valuenow',Math.floor(pct));
 };
 let combined;
 try{
  const votes=await classifyJob(data,rev,progress);if(!votes||rev!==revision)return;
  let pos=0;
  combined=assemble(data,votes);
  for(const row of combined){row.source=data[pos++][3];row.batch=1}
 }catch(error){
  if(rev!==revision)return;
  throw Error(error instanceof TypeError?'Connection unavailable. Retry the analysis.':error.message)
 }
 if(rev!==revision)return
 expectedMs=0;phaseText.textContent='Preparing results…';
 await new Promise(resolve=>setTimeout(resolve,35));if(rev!==revision)return;
 all=combined;page=0;sortIndex=-1;sortSign=1;updateSort();
 let missing=species.filter((sp,i)=>all.some(a=>a[i+3]==='N/A'));
 document.getElementById('sourceFasta').textContent=inputName||'Pasted FASTA';
 stats.textContent=all.length+' sequences · Min–Max over all sequences · '+(nSpecies-missing.length)+' of '+nSpecies+' species complete';
 msg.textContent=missing.length?'No complete prediction for '+missing.join(', ')+'. Retry the analysis.':data.every(r=>r[2]===data[0][2])?'Only one distinct peptide. All 57 normalized values are zero. These calls are not informative.':'';
 if(warning)msg.textContent=warning+' '+msg.textContent;
 overview.hidden=results.hidden=false;overviewDraw();if(warning)totalRecords.textContent+=' · '+skipped.length+' skipped (X)';draw();const duration=endTimer(true);previousRun={ms:duration,n:data.length,pep};
 stats.textContent+=' · '+clockText.textContent;
 overview.scrollIntoView({behavior:'smooth'})
 }catch(e){if(rev===revision)endTimer(false);if(rev===revision)msg.textContent=e instanceof TypeError?'Cloud service unavailable. Please retry after the server starts.':e.message}
 finally{run.disabled=false;run.textContent='Review sequences →'}
};
function csvField(v){return '"'+(/^[=+@-]/.test(v)?"'":'')+v.replaceAll('"','""')+'"'}
const csvFilters=[
 {id:'strictTrue',index:majorityIndex+1,value:'TRUE'},
 {id:'majorityTrue',index:majorityIndex,value:'TRUE'},
 {id:'strictFalse',index:majorityIndex+1,value:'FALSE'}
];
function downloadCsv(filter){
 const suffix=filter?'_'+columns[filter.index]+'_'+filter.value:'';
 const chunks=['\ufeff'];for(let offset=0;offset<all.length;offset+=5000){
 let rows=all.slice(offset,offset+5000);
 if(filter)rows=rows.filter(row=>row[filter.index]===filter.value);
 if(offset && !rows.length)continue;
 let lines=[[...headers,...species.map(s=>s+'_TRUE_votes'),'Input FASTA','Batch'],...rows.map(r=>[...displayOrder.map(i=>i<3?r[i]:r[i].split(' ')[0]),...r.slice(3,majorityIndex).map(v=>v.split(' ')[1]?.split('/')[0]??''),r.source||inputName||'Pasted FASTA',String(r.batch)])];if(offset)lines.shift();
 let csvText=lines.map(r=>r.map(csvField).join(',')).join('\r\n');
 chunks.push(csvText+"\r\n")}
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(chunks,{type:'text/csv'}));a.download=(inputName.replace(/\.[^.]+$/,'')||'ORFability')+'_'+nSpecies+'_species'+suffix+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}

document.getElementById('csv').onclick=()=>downloadCsv();
for(const filter of csvFilters){
 document.getElementById(filter.id).onclick=()=>downloadCsv(filter);
}
