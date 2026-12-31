const $ = id => document.getElementById(id);
let busy = false;
function show(d){
  $('connection').textContent = 'Service online'; $('connection').className='state ok';
  $('uptime').textContent = d.uptime_seconds+'s'; $('requests').textContent=d.requests;
  $('errors').textContent=d.errors; $('latency').textContent=d.average_ms===null?'—':d.average_ms+' ms'; $('version').textContent='v'+d.version;
  const rows=d.routes.map(r=>{const tr=document.createElement('tr');for(const v of [r.route,r.status,r.count]){const td=document.createElement('td');td.textContent=v;tr.append(td)}return tr});
  if(!rows.length){let tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=3;td.textContent='No requests observed yet';tr.append(td);rows.push(tr)}
  $('ledger').replaceChildren(...rows);
  if(d.probes.length){
    const peak=Math.max(...d.probes.map(p=>p.ms),.001);
    $('peak').textContent='Peak: '+peak+' ms';
    const bars=d.probes.map(p=>{const bar=document.createElement('div');bar.className='bar';bar.style.height=Math.max(2,p.ms/peak*100)+'%';bar.title=p.ms+' ms';return bar});
    $('chart').replaceChildren(...bars);$('chart').setAttribute('aria-label',d.probes.length+' probes; highest '+peak+' ms');
  }
}
async function refresh(){if(busy)return;busy=true;try{const r=await fetch('/api/status',{cache:'no-store',signal:AbortSignal.timeout(3000)});if(!r.ok)throw Error();show(await r.json())}catch{$('connection').textContent='Service unavailable';$('connection').className='state bad'}finally{busy=false}}
$('probe').addEventListener('click',async()=>{const b=$('probe');b.disabled=true;try{const r=await fetch('/api/probe',{signal:AbortSignal.timeout(3000)});if(!r.ok)throw Error();}catch{$('connection').textContent='Probe failed';$('connection').className='state bad'}finally{b.disabled=false;refresh()}});
refresh();setInterval(refresh,2000);
