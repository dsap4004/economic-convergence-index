const $=id=>document.getElementById(id)
const fmt=(n,d=2)=>n==null?'—':n.toLocaleString('en-US',{maximumFractionDigits:d})
const pct=n=>n==null?'Unknown':fmt(n,1)+'%'
const link=(url,title)=>'<a href="'+url+'">'+title+' ↗</a>'
const day=86400000
const age=date=>Math.floor((Date.now()-Date.parse(date))/day)
function theme(dark){
 document.documentElement.classList.toggle('dark',dark)
 $('theme').textContent=dark?'☀ Light':'☾ Dark'
}
theme(localStorage.theme?localStorage.theme==='dark':matchMedia('(prefers-color-scheme:dark)').matches)
$('theme').onclick=()=>{
 const dark=!document.documentElement.classList.contains('dark')
 localStorage.theme=dark?'dark':'light'
 theme(dark)
}
function render(data){
 const {study,reg,series,books,meta,state,score,channel,rotation,crosscheck}=data
 const f=books.at(-1)
 const flags=Object.keys(study.state.errors),sources=[]
 for(const [name,d] of Object.entries(study.latest)){
  const item=study.meta[name].at(-1)
  sources.push(link(item.requests[0].url,name)+' through '+d+'<br>Retrieved '+item.at)
  if(age(d)>(name==='deposits'?21:5)&&!flags.includes(name))flags.push(name)
 }
 for(const [id,archive] of Object.entries(meta)){
  const recent=archive.at(-1)
  if(state.errors[id]||age(recent.end)>3)flags.push(id.toUpperCase())
  sources.push(link(recent.url,'Coin Metrics · '+id.toUpperCase())+' through '+recent.end+'<br>Retrieved '+recent.at)
 }
 if(age(f.date)>150||state.errors.sec)flags.push('SEC')
 if(!state.at||age(state.at)>1)flags.push('daily refresh')
 $('status').className=flags.length?'warn':''
 $('status').textContent=(navigator.onLine?'':'Offline · ')+(flags.length?'Stale or unverified — '+flags.join(', ')+' · ':'')+'Last successful data retrieval '+[f.at,...Object.values(study.meta).map(a=>a.at(-1).at),...Object.values(meta).map(a=>a.at(-1).at),crosscheck.at].sort((a,b)=>Date.parse(a)-Date.parse(b)).at(-1)
 const r=study, channels=reg.channels
 const latestDay=k=>Object.keys(series).reverse().find(d=>series[d][k]!=null)
 const keys5=['depositMix','btcReserve','turnover','ETHJoint','classified']
 const ds=keys5.map(latestDay),rows=ds.map(d=>series[d]||{})
 const [a,b,c,e,z]=rows,win=r.annual[ds[2]],pos=r.positions[ds[4]]
 const money=n=>n==null?'—':'$'+Intl.NumberFormat('en',{notation:'compact',maximumFractionDigits:3}).format(n)
 const src=k=>r.meta[k]?link(r.meta[k].at(-1).requests[0].url,k):k
 const vals=[a.depositMix,b.btcReserve,null,e.ETHJoint,z.nativeRotation]
 const notes=[
 a.IBIT?'Trust assets '+money(a.IBIT+a.ETHA)+' vs deposits '+money(a.bankUSD)+'. Separate comparison with '+money(a.IAU)+' in gold trust assets · '+pct(a.goldMix)+' '+src('IAU'):'',
 b.IBIT?'IBIT '+money(b.IBIT)+' / '+money(b.IBIT+b.ETHA)+' combined. ETHA '+money(b.ETHA)+'.':'',
 (win?'365 days · '+money(win.inbound)+' net creations across '+win.positive+' days and '+money(win.outbound)+' net redemptions across '+win.negative+' days. Productive attribution unknown in both directions. ':'')+'Exchange flows through '+channel.end+' · '+fmt(channel.inbound)+' BTC in / '+fmt(channel.outbound)+' BTC out.',
 e.ETHCredit!=null?'ETH reserve '+pct(e.ethReserve)+' × credit '+pct(e.ETHShare)+' under the square root. ETH used '+money(e.ETHCredit)+' / '+money(e.BTCCredit+e.ETHCredit)+' combined.':'',
 (pos?'Blocks '+pos.first+'–'+pos.last+' · '+pos.events.length+' single-leg events · '+pos.excluded+' multi-leg logs excluded. Classified '+pct(pos.coverage)+' · bounds '+pos.bounds.map(pct).join('–')+'. '+Object.entries(pos.directions).map(([k,v])=>k+' internal '+money(v.internal)+' / '+money(v.total)+' classified, '+money(v.unknown)+' unknown').join(' · ')+' '+pos.events.slice(0,4).map(x=>link('https://etherscan.io/tx/'+x.tx,x.asset+' '+x.action)).join(' '):'')+' '+link(rotation.url,'Unclassified Lido example')]
 const interval=(s,max)=>'<div class="interval" aria-label="Logical bounds"><i style="width:'+100*s.lower/max+'%"></i><em style="width:'+100*(s.upper-s.lower)/max+'%"></em></div>'
 const m=score.migration
 $('asof').textContent='30 ECI points'
 $('migration').innerHTML=interval(m,30)+'<p>'+(m.total==null?'Completion unavailable':pct(100*m.total/30))+' · '+m.coverage+'/30 points calibrated · bounds '+fmt(m.lower)+'–'+fmt(m.upper)+'</p>'
 $('bars').innerHTML=reg.stages.map(([k,title,formula,scope],i)=>{
  const v=vals[i],key=keys5[i],ch=channels[i===4?'nativeRotation':key]
  return '<details><summary><span class="num">0'+(i+1)+'</span><span>'+title+'</span>'+(v==null?'<small>Unknown</small>':'<b>'+fmt(v,2)+'% <small>proxy</small></b>')+'<span class="track '+(v==null?'empty':'')+'">'+(v==null?'':'<span style="width:'+v+'%"></span>')+'</span></summary><small>'+ch[0]+' · '+(ds[i]||'Unavailable')+'</small><p><b>'+formula+'</b></p><p>'+scope+'</p><p>'+notes[i]+'</p><p>'+ch[1]+' · '+ch[3].split(',').map(src).join(' · ')+'</p><p>Migration weight · '+(reg.dimensions['Economic cycle migration'][k]||0)+' points</p></details>'
 }).join('')

 $('score').innerHTML='<h2>Composite ECI</h2>'+interval(score,100)+'<strong>'+(score.total??'Uncalibrated')+'</strong><p>Logical bounds '+score.lower+'–'+score.upper+' / 100</p><p>'+score.coverage+'% weighted coverage · No approved anchors. Missing points stay open.</p><details><summary>Weights &amp; calculation</summary>'+Object.entries(reg.dimensions).map(([name,w])=>'<p>'+name+' · '+Object.values(w).reduce((a,b)=>a+b)+'<br>'+Object.entries(w).map(([k,v])=>k+' '+v).join(' · ')+'</p>').join('')+'<p>'+reg.normalization+' Bounds add all unknown weights to known points.</p></details>'
 $('comparison').innerHTML='<h2>Path &amp; destination</h2><p>Predicted path · BTC savings to ETH capture. Trust exposure and utilized margin credit · '+(ds[3]||'No overlap')+'.</p><table><tr><th>Base</th><th>Reserve</th><th>Credit</th><th>Capture</th></tr>'+['BTC','ETH'].map(a=>'<tr><td>'+a+'</td>'+['m','p','c'].map(k=>'<td>'+pct(e[{m:a.toLowerCase()+'Reserve',p:a+'Share',c:a+'Joint'}[k]])+'</td>').join('')+'</tr>').join('')+'</table><p>Global migration and other ecosystems remain unmeasured.</p>'
 $('sources').innerHTML='<h2>Source health</h2><p>'+sources.join('</p><p>')+'</p><p>'+link(f.url,'Coinbase · SEC')+' through '+f.date+'<br>Retrieved '+f.at+'</p><p>'+link(crosscheck.url,'Independent ETH check')+' · '+Object.entries(crosscheck.values).map(([d,n])=>d+' ≈ '+fmt(n)+' tx').join(' · ')+'. Separate rounded sample.</p>'
 const messages=document.createElement('p')
 messages.textContent='Last automated attempt · '+(state.at||'Pending')+' '+Object.entries({...state.errors,...study.state.errors}).filter(([k,v])=>v).map(([k,v])=>k+' '+v).join(' / ')
 $('sources').append(messages)
 const keys={...Object.fromEntries(Object.entries(channels).map(([k,v])=>[k,v[0]])),subscriptions:'IBIT creations · 365d USD',redemptions:'IBIT redemptions · 365d USD',bankUSD:'US deposits · USD',IBIT:'IBIT net assets · USD',ETHA:'ETHA net assets · USD',IAU:'Gold trust · USD',BTCCredit:'BTC credit · USD',ETHCredit:'ETH credit · USD',classified:'Classified sample %',eth_TxCnt:'Ethereum · transactions',legacy:'Coinbase cash mix',bitcoin:'Coinbase BTC',capture:'Coinbase ETH capture',competitor:'Coinbase BTC capture',eth_ratio:'ETH · residual / issuance (%)',eth_residual:'ETH · supply residual'}
 for(const asset of Object.keys(meta))for(const [k,unit] of Object.entries(reg.units)){
  if(asset==='ltc'&&k.includes('Flow'))continue
  keys[asset+'_'+k]??=asset.toUpperCase()+' · '+k+' ('+unit+')'
 }
 const dates=Object.keys(series)
 const last=dates.filter(d=>series[d].eth_ratio!=null).at(-1)
 function offset(d,n){return new Date(Date.parse(d)-n*day).toISOString().slice(0,10)}
 const [prior,latest]=data.feedback
 const movement=k=>!prior||!latest?null:Math.sign(latest[k]-prior[k])
 const windows=data.feedback.map(m=>m?'<p>Through '+m.end+' · '+fmt(m.demand)+' transactions · '+fmt(m.capture)+' ETH residual / '+fmt(m.issued)+' issued</p>':'<p>Incomplete period</p>').join('')
 const diag={'1,1':'Reintegration','1,-1':'Possible transmission lag','1,0':'Expansion without reintegration','0,1':'Capture improvement','-1,1':'Possible extraction','-1,-1':'Divergence'}
 $('feedback').innerHTML='<h2>Demand &amp; monetary feedback</h2><p>ETH · '+last+' · proxy</p><h2>'+pct(series[last].eth_ratio)+' residual / issuance</h2><p>Issuance less net supply growth approximates burn after London. Supply revisions, penalties and timing can distort it. Negative residuals are omitted. Ratios can exceed 100%.</p><p><b>'+(diag[[movement('demand'),movement('capture')]]||'No directional finding')+'</b> · Two adjacent 30-day totals using issuance and closing stocks at each boundary.</p>'+windows+'<p>Rising transaction counts and rising capture suggest reintegration. Both falling suggests divergence. More activity with falling capture suggests a transmission failure. Low burn alone is inconclusive.</p><p>L2 pass-through, blob burn, validator pay and capacity remain unresolved. Upgrades earn no points.</p>'
 $('metric').innerHTML=Object.entries(keys).map(([k,t])=>'<option value="'+k+'">'+t+'</option>').join('')
 function chart(){
  const key=$('metric').value, quarterly=['legacy','bitcoin','capture','competitor'].includes(key)
  const ratio=quarterly||key in channels||['classified','eth_ratio'].includes(key)
  const all=dates.filter(d=>series[d][key]!=null),end=all.at(-1)
  if(!end){$('plot').textContent='No observations';$('current').textContent=$('changes').textContent='';return}
  const n=+$('range').value, start=n?offset(end,n):all[0], ds=all.filter(d=>d>=start)
  const v=d=>series[d][key], w=Math.max(240,$('plot').clientWidth),h=200,hi=Math.max(1,...ds.map(v))
  const x=d=>54+(w-68)*(Date.parse(d)-Date.parse(start))/Math.max(day,Date.parse(end)-Date.parse(start))
  const y=d=>h-180*v(d)/hi
  const describe=d=>{$('current').textContent=d+'  ·  '+fmt(v(d),4)+(ratio?'%':'')+'  ·  '+ds.length+' observations'}
  describe(end)
  let path='',dots=''
  ds.forEach((d,i)=>{
   const gap=i?(Date.parse(d)-Date.parse(ds[i-1]))/day:Infinity
   path+=(gap>(quarterly?92:["depositMix","bankUSD"].includes(key)?7:1)?'M':'L')+x(d).toFixed(2)+' '+y(d).toFixed(2)
   if(quarterly||ds.length<=45||gap>1)dots+='<circle cx="'+x(d)+'" cy="'+y(d)+'" r="3" fill="var(--green)"/>'
  })
  $('plot').innerHTML='<svg role="img" aria-label="'+keys[key]+'" viewBox="0 0 '+w+' 230" fill="var(--muted)" font-size="11">'+[0,.5,1].map(f=>'<path stroke="var(--line)" d="M53 '+(h-f*180)+'H'+w+'"/><text y="'+(h-f*180+4)+'">'+Intl.NumberFormat('en',{notation:'compact'}).format(f*hi)+'</text>').join('')+'<path fill="none" stroke="var(--green)" stroke-width="1.6" d="'+path+'"/>'+dots+'<text x="54" y="222">'+start+'</text><text x="'+w+'" text-anchor="end" y="222">'+end+'</text><line id="cursor" stroke="var(--muted)" y1="15" y2="200" visibility="hidden"/></svg>'
  $('plot').onpointermove=e=>{
   const pos=e.clientX-$('plot').getBoundingClientRect().left
   let lo=0,hi=ds.length-1
   while(lo<hi){let m=(lo+hi)>>1;if(x(ds[m])<pos)lo=m+1;else hi=m}
   const d=ds[lo];describe(d)
   for(const a of ['x1','x2'])$('cursor').setAttribute(a,x(d))
   $('cursor').setAttribute('visibility','visible')
  }
  $('plot').onpointerleave=()=>{describe(end);$('cursor').setAttribute('visibility','hidden')}
  $('changes').innerHTML=['Day','Week','Month','Quarter','Year'].map((label,i)=>{
   const dt=new Date(end)
   if(i<2)dt.setUTCDate(dt.getUTCDate()-(i?7:1))
   else{
    const date=dt.getUTCDate()
    dt.setUTCMonth(dt.getUTCMonth()-[0,0,1,3,12][i],1)
    const limit=new Date(Date.UTC(dt.getUTCFullYear(),dt.getUTCMonth()+1,0)).getUTCDate()
    dt.setUTCDate(quarterly?limit:Math.min(date,limit))
   }
   const prev=series[dt.toISOString().slice(0,10)]?.[key]
   const change=prev==null?'—':ratio?fmt(v(end)-prev)+' pp':prev?pct(100*(v(end)/prev-1)):'—'
   return '<span>'+label+' <b>'+change+'</b></span>'
  }).join('')
 }
 $('range').onchange=$('metric').onchange=window.onresize=chart
 $('metric').value='btcReserve'
 chart()
 $('matrix').innerHTML='<p>Observation counts by year · * partial year · '+reg.scope+'</p><table><tr><th>Series</th>'+Object.entries(data.coverage).map(([y,c])=>'<th>'+y+(c.partial?'*':'')+'</th>').join('')+'</tr>'+Object.entries({...keys,cycle:'Cycle',internal:'Internalization'}).map(([k,l])=>'<tr><td>'+l+'</td>'+Object.values(data.coverage).map(c=>'<td>'+(c[k]??'—')+'</td>').join('')+'</tr>').join('')+'</table>'
 if(window.snapshot){
  $('json').href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}))
  const cols=[...new Set(Object.values(series).flatMap(Object.keys))]
  $('csv').href=URL.createObjectURL(new Blob([['date',...cols].join(',')+'\n'+dates.map(d=>[d,...cols.map(k=>series[d][k])].join(',')).join('\n')],{type:'text/csv'}))
 }
}
if(window.snapshot)render(window.snapshot)
else{
 if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js')
 const refresh=()=>fetch('snapshot.json',{cache:'no-store'}).then(r=>r.json()).then(render).catch(e=>{$('status').textContent='Unable to refresh snapshot · '+e.message;console.error(e)})
 refresh()
 window.addEventListener('online',refresh)
 window.addEventListener('offline',()=>{$('status').textContent='Offline · '+$('status').textContent})
}
