const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s)), app=$('#app')
const icons={
map:'M12 16v-4m-7 5v-5h14v5m-7-5V7 M9 3h6v4H9zM2 17h6v4H2zm14 0h6v4h-6z',
box:'M3 7l9-5 9 5v10l-9 5-9-5V7zm0 0 9 5 9-5m-9 5v10M7.5 4.5l9 5',
layers:'M2 8l10-5 10 5-10 5L2 8zm0 4 10 5 10-5M2 16l10 5 10-5',
compare:'M3 7h17l-4-4m5 14H4l4 4M20 7l-4 4M4 17l4-4',
search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5',
drive:'M3 13l3-9h12l3 9v6H3v-6zm0 0h18M6 16h.1m3 0h.1',
refresh:'M3 10a9 9 0 0 1 15-5l3 3m0-6v6h-6M21 14a9 9 0 0 1-15 5l-3-3m0 6v-6h6',
help:'M22 12a10 10 0 1 0-20 0 10 10 0 1 0 20 0zM9 9a3 3 0 0 1 6 0c0 2-3 2-3 5m0 3h.01',
right:'M9 6l6 6-6 6',left:'M15 6l-6 6 6 6',down:'M6 9l6 6 6-6',arrow:'M4 12h16m-6-6 6 6-6 6',
close:'M6 6l12 12M6 18 18 6',copy:'M8 8h13v13H8z M15 5V3H3v12h2',plus:'M5 12h14m-7-7v14',
export:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',open:'M14 3h7v7M21 3l-10 10m-2-8H4v15h15v-5',
check:'M4 13l5 5L20 6',warn:'M12 3l10 17H2L12 3zm0 6v5m0 3h.1',folder:'M3 6V4h7l3 3h8v12H3V6zm0 4h18',
list:'M8 5h13M8 12h13M8 19h13M3 5h.5M3 12h.5M3 19h.5',
file:'M5 3h9l5 5v13H5z M14 3v6h5M9 14h6m-6 3h4',
shield:'M12 2l8 3v6c0 5-3 8-8 11-5-3-8-6-8-11V5l8-3zM8 12l3 3 5-6',
info:'M22 12a10 10 0 1 0-20 0 10 10 0 1 0 20 0ZM12 11v6M12 7h.1',
filter:'M3 5h18M6 12h12M9 19h6',clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l4 2',
node:'M15 5a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM8 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0zm14 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM6 15l5-7m2 0 5 7M8 18h8'
}
const I=(name,n=16)=>`<svg aria-hidden="true" class="ico" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[name]}"/></svg>`
function logo(n){return `<svg width="${n}" height="${n}" viewBox="0 0 36 36" fill="none"><path fill="#ffb481" d="M1 12 17.8 2 35 12 28.8 15.5 17.8 9 7 15.5Z"/><path fill="#ff9052" d="m1 20 17-10 17 10-6.2 3.6L18 17 7 23.6Z"/><path fill="#d76432" d="m1 28 17-10 17 10-6.2 3.6L18 25 7 31.6Z"/></svg>`}
const E=t=>String(t??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
const num=n=>Number(n).toLocaleString('en-US'), bytes=n=>{let i=0;while(n>=1024&&i<4){i++;n/=1024}return (i?n.toFixed(n>=100?1:2):n)+' '+['B','KiB','MiB','GiB','TiB'][i]}
const date=t=>new Date(t*1000).toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'})
const count=(n,word)=>num(n)+' '+word+(n==1?'':'s')
const a=(cmd,...args)=>`data-do="${E(JSON.stringify([cmd,...args]))}"`
const b=(label,icon,cmd,args=[],css='btn',title='')=>`<button class="${css}" ${a(cmd,...args)} title="${E(title||label)}" aria-label="${E(title||label)}">${icon?I(icon):''}${E(label)}</button>`
const sq=(icon,hint,cmd,...args)=>b('',icon,cmd,args,'square',hint)
const opt=(v,w,q)=>`<option value="${E(v)}" ${q===v?'selected':''}>${E(w)}</option>`
const empty=(title,body='',icon='layers',extra='')=>`<div class="empty fill"><div class="iconBox">${I(icon,23)}</div><h3>${E(title)}</h3><p>${E(body)}</p>${extra}</div>`
const search=(id,hint,value='',key='')=>`<label class="search">${I('search',15)}<input type="search" id="${id}" placeholder="${E(hint)}" autocomplete="off" value="${E(value)}">${key?'<span class="key">'+key+'</span>':''}</label>`
const segments=(cmd,items,current)=>`<div class="segments">${items.map(([v,label,icon])=>b(label,icon,cmd,[v],current===v?'on':'')).join('')}</div>`
const chip=(title,css='')=>`<span class="chip ${css}">${E(title)}</span>`
const bar=(n,t,c='present')=>n?`<div class="${c}" style="width:${100*n/t}%"></div>`:''
const rule='<div class="rule"></div>', dot='<span class="dot"></span>'
let waiting={},serial=0,loader=0,timer
function showLoading(msg){$('#busytext').textContent=msg;$('#proglabel').textContent='Working locally';$('#progress').style.width='4%';$('#busy').className='visible'}
function bridge(cmd,args={},msg=''){
 return new Promise((ok,fail)=>{
   let id=++serial;waiting[id]={ok,fail}
   if(msg){showLoading(msg);loader=id}
   window.chrome.webview.postMessage({id,cmd,args})
 })
}
window.chrome.webview.addEventListener('message',ev=>{
 const r=ev.data, w=waiting[r.id];if(!w)return
 if(r.progress){if(loader===r.id){
   let p=r.progress;$('#busytext').textContent=p.message;$('#progress').style.width=100*p.done/Math.max(1,p.total)+'%'
   $('#proglabel').textContent=p.total>1000000?bytes(p.done)+' / '+bytes(p.total):num(p.done)+' / '+num(p.total)
 }return}
 delete waiting[r.id]
 if(loader===r.id){loader=0;$('#busy').className=''}
 if(r.error)w.fail(new Error(r.error));else w.ok(r.data)
})
function notify(t){let el=$('#toast');el.textContent=t;el.style.display='block';clearTimeout(timer);timer=setTimeout(()=>el.style.display='none',3300)}
function close(){ $('#overlay').className='';$('#overlay').innerHTML='';backAction=null }
let backAction=null
function modal(title,content,footer='',wide=false,back=null){
 backAction=back;$('#overlay').className='open'
 $('#overlay').innerHTML=`<div class="modal ${wide?'wide':''}" role="dialog" aria-modal="true"><div class="modalhead spread"><div class="row">${back?sq('left','Back','back'):''}<h2>${E(title)}</h2></div>${sq('close','Close','close')}</div><div class="content">${content}</div>${footer?'<div class="foot">'+footer+'</div>':''}</div>`
}
function error(e){$('#busy').className='';modal('Could not complete that action',`<div class="callout error copyable">${E(e.message||e)}</div>`,b('Close',null,'close'))}
const route={close,back:()=>backAction?.(),refresh:()=>refresh(),reveal:path=>bridge('reveal',{path}),copy:async text=>{await bridge('copy',{text});notify('Copied to clipboard')},save:async(name,text)=>{if(await bridge('save',{name,text}))notify('Report saved')}}
document.addEventListener('click',ev=>{let el=ev.target.closest('[data-do]');if(!el){if(ev.target.id==='overlay')close();return}
 let [cmd,...args]=JSON.parse(el.dataset.do);Promise.resolve().then(()=>route[cmd](...args)).catch(error)})
document.addEventListener('keydown',ev=>{
 if(ev.key==='Escape')close()
 if(ev.key==='Tab'&&$('#overlay').classList.contains('open')){
  const els=$$('#overlay input,#overlay select,#overlay button,#overlay summary')
  if(!els.includes(document.activeElement)||(!ev.shiftKey&&document.activeElement===els.at(-1))||(ev.shiftKey&&document.activeElement===els[0])){
   ev.preventDefault();(ev.shiftKey?els.at(-1):els[0])?.focus()
  }
 }
 if((ev.ctrlKey&&ev.key.toLowerCase()==='f')||(ev.key==='/'&&!/input|select/i.test(document.activeElement.tagName))){
  ev.preventDefault();let x=$('#overlay input')||$('#app input');x?.focus();x?.select()
 }
 if(ev.key==='F5'&&!loader&&!$('#overlay').classList.contains('open')){ev.preventDefault();refresh().catch(error)}
})
let db,libs,scenes,packages,current,target,plan,view='scenes',before,after,diff,sideQ='',sideLib='',sideType='saved',graphMode='map',sceneLimit=80,planSerial=0
const lib=id=>libs.get(id), scene=id=>scenes.get(id), pkg=(l,u)=>packages.get(l+'|'+u), drive=id=>lib(id)?.label||'—'
const libOptions=(q,all=true)=>(all?opt('','All libraries',q):'')+db.libs.filter(l=>l.online).map(l=>opt(l.id,l.label+'  '+l.name,q)).join('')
const totalBytes=arr=>arr.reduce((n,p)=>n+p.size,0)
function nav(){
 $('#nav').innerHTML=[['scenes','Scene map','node'],['compare','Compare','compare'],['packages','Packages','box']].map(([v,t,i])=>b(t,i,'view',[v],view===v?'active':'')).join('')
 $('#tools').innerHTML=b(db.libs.filter(x=>x.online).length+(db.libs.filter(x=>x.online).length===1?' library':' libraries'),'drive','libraries')+'<div class="vr"></div>'+sq('refresh','Rescan libraries (F5)','refresh')+sq('help','How Scene Relay works','help')
}
async function refresh(cmd='scan',args={}){
 close()
 db=await bridge(cmd,args,'Reading your libraries')
 if(!db){return}
 libs=new Map(db.libs.map(v=>[v.id,v]));scenes=new Map(db.scenes.map(v=>[v.id,v]));packages=new Map(db.packages.map(v=>[v.lib+'|'+v.uid,v]))
 if(!scene(current)){current=db.scenes[0]?.id;sideType=scene(current)?.uid?'packed':'saved'}
 if(!lib(target)?.online)target=db.libs.find(x=>x.online&&x.id!==scene(current)?.lib)?.id||scene(current)?.lib
 if(!scene(after))after=current
 if(!scene(before))before=(db.scenes.find(x=>x.id!==after&&x.lib===scene(after)?.lib)||db.scenes[1]||db.scenes[0])?.id
 if(!lib(sideLib)?.online)sideLib=''
 if(!lib(pkgLib)?.online)pkgLib=''
 diff=null;plan=null;checked.clear()
 await openView(view)
}
async function openView(v){
 close();view=v;nav()
 if(!db.libs.some(x=>x.online)){app.innerHTML=empty('Add your VaM library','Select a VaM installation that contains AddonPackages.','drive',b('Manage libraries','drive','libraries',[],'primary'));return}
 if(v==='packages'){packageView();return}
 if(!current){app.innerHTML=empty('No scenes found','Choose another library or open Packages.','file',b('Manage libraries','drive','libraries'));return}
 if(v==='compare'){await compareView();return}
 app.innerHTML=`<div class="sidebar"><div class="sidehead"><div class="spread"><h2>Scenes</h2><span id="scount" class="count"></span></div>${search('sceneQ','Find a scene',sideQ,'/')}${segments('sideType',[['saved','Saves'],['packed','In packages']],sideType)}<select class="full" id="sideLib">${libOptions(sideLib)}</select></div><div id="sidelist" class="siderows scroll"></div><div class="sidefoot spread"><span class="tiny">${num(db.scenes.length)} scenes indexed</span>${sq('folder','Library settings','libraries')}</div></div><section id="detail" class="viewport"></section><aside class="rail" id="rail"></aside>`
 $('#sceneQ').oninput=e=>{sideQ=e.target.value;sceneLimit=80;sideList()};$('#sideLib').onchange=e=>{sideLib=e.target.value;sceneLimit=80;sideList()}
 sideList();await scenePage()
}
function sceneBtn(s,cmd='selectScene',other=''){
 return `<button class="item ${s.id===current&&cmd==='selectScene'?'sel':''}" title="${E((s.uid?s.uid+':/':'')+s.rel)}" ${a(cmd,s.id,other)}><span class="iconTile">${I(s.uid?'box':'layers',17)}</span><span class="fill"><span class="iname">${E(s.name)}</span><span class="tiny ellipsis">${E(drive(s.lib))} &nbsp;·&nbsp; ${E(s.uid||date(s.mtime))}</span></span></button>`
}
function sideList(keep=false){
 let q=sideQ.toLowerCase().trim(),matches=db.scenes.filter(s=>(sideLib===''||s.lib===sideLib)&&!!s.uid===(sideType==='packed')&&(!q||(s.name+' '+s.uid+' '+s.rel).toLowerCase().includes(q)))
 let el=$('#sidelist'),scroll=el.scrollTop;$('#scount').textContent=num(matches.length)
 el.innerHTML=matches.slice(0,sceneLimit).map(s=>sceneBtn(s)).join('')+(matches.length>sceneLimit?b('More scenes','down','moreScenes',[],'btn full'):'')||empty('No matches','Try a different search or library.','search')
 el.scrollTop=keep?scroll:0
}
Object.assign(route,{view:openView,sideType:v=>{sideType=v;sceneLimit=80;$$('.sidehead .segments button').forEach((el,i)=>el.classList.toggle('on',v===(i?'packed':'saved')));sideList()},moreScenes:()=>{sceneLimit+=80;sideList(true)},
 selectScene:async id=>{
  let s=scene(id);if(scene(current)?.lib!==s.lib)target=db.libs.find(x=>x.online&&x.id!==s.lib)?.id||s.lib
  current=id;plan=null
  if(view!=='scenes'||$('#overlay').classList.contains('open')){sideQ='';sideLib='';sideType=s.uid?'packed':'saved';await openView('scenes');return}
  sideList(true);await scenePage()
 },
 map:v=>{graphMode=v;graphFrame()},details:()=>sceneInfo(),plan:()=>reviewKit(),exportPlan:()=>route.save('Scene plan.txt',planText()),exportDiff:()=>route.save('Scene comparison.txt',diffText())
})
async function scenePage(){
 const s=scene(current),rev=++planSerial;plan=null
 $('#detail').innerHTML=`<div class="mainhead"><div class="spread"><div class="fill"><div class="row cap breadcrumb"><span class="orange">${E(drive(s.lib))}</span>${I('right',12)}<span class="ellipsis">${E(s.uid||'Saved scene')}</span></div><h1>${E(s.name)}</h1></div>${sq('folder','Show in Explorer','reveal',s.path)}</div><div id="stats" class="row stats">Reading scene…</div></div><div class="visual" id="visual"></div>`
 $('#rail').innerHTML=''
 try{
  const data=await bridge('plan',{scene:s.id,target})
  if(rev!==planSerial||view!=='scenes')return
  plan=data;let m=plan.stats
  $('#stats').innerHTML=[count(m.atoms,'atom'),m.people===1?'1 person':m.people+' people',count(m.morphs,'morph'),count(m.clothing,'clothing item'),count(m.plugins,'plugin')].map(x=>'<span>'+x.replace(/^(\d+)/,'<b>$1</b>')+'</span>').join('')+`<button style="margin-left:12px" class="link" ${a('details')}>Details ${I('right',12)}</button>`
  graphFrame();rail()
 }catch(e){if(rev===planSerial&&$('#visual')){$('#stats').textContent='Cannot read scene';$('#visual').innerHTML=empty('Unable to inspect this save',e.message,'warn',b('Rescan','refresh','refresh'))}}
}
const states={copy:'To copy',present:'Installed',missing:'Missing',review:'Review'}
const state=n=>n.alerts.length&&n.state==='present'?'review':n.state
const tidy=s=>s.replace(/_+/g,' ').trim()||s
const parts=()=>{let o={copy:[],present:[],missing:[],review:[]};for(let n of plan.nodes)o[state(n)].push(n);return o}
const nodeBtn=n=>`<button class="pkgMini" ${a('node',n.uid)}><span class="${state(n)}">${I('box',19)}</span><span class="fill"><b class="ellipsis">${E(tidy(n.name))}</b><span class="tiny ellipsis">${E(n.creator)} ${n.version!==''?' · v'+n.version:''} ${n.size?' · '+bytes(n.size):''}</span></span>${I('right',13)}</button>`
function rail(){
 const groups=parts(),total=plan.nodes.length,s=scene(current),needs=[...groups.missing,...groups.review,...groups.copy],same=target===s.lib
 $('#rail').innerHTML=`<div class="spread"><h2>Transfer plan</h2>${sq('export','Save a text report','exportPlan')}</div><div class="railscroll"><div class="target row"><span class="drive">${I('drive',19)}</span><div class="fill"><div class="cap" style="font-size:9.5px;margin:0 4px 4px">Check against</div><select id="target" class="full">${libOptions(target,false)}</select></div></div>
 <div class="spread"><div class="figure">${groups.present.length}<small> / ${total}</small></div>${chip(same?'Source check':drive(s.lib)+'  →  '+drive(target))}</div><div class="tiny">Packages matched on ${E(drive(target))}</div>
 <div class="bar">${Object.entries(groups).reverse().map(([k,g])=>bar(g.length,total,k)).join('')}</div>
 ${['present','copy','missing','review'].filter(k=>k==='present'||groups[k].length).map(k=>`<div class="spread metric"><span class="row"><span class="dot ${k}"></span>${states[k]}</span><b>${groups[k].length}</b></div>`).join('')}
 ${rule}
 ${needs.length?`<div class="cap" style="margin-bottom:7px">${groups.review.length||groups.missing.length?'Needs attention':'Missing on '+E(drive(target))}</div>${needs.slice(0,6).map(nodeBtn).join('')}${needs.length>6?b('See all '+needs.length,'list','plan',[],'link'):''}`:`<div class="row green">${I('check')} All listed packages matched</div>`}
 ${plan.reviews.length?`<div class="callout warn" style="margin-top:12px">${E(plan.reviews[0])}</div>`:''}
 ${plan.notes.length?`<div class="callout" style="margin-top:15px"><div class="row" style="margin-bottom:5px;color:#d4d9e2">${I('info',14)} <b>Check in VaM</b></div>${plan.contexts.length?'This save uses SELF paths. Resolution can depend on the plugin.':E(plan.notes[0])}<br>${b('View references',null,'details',[],'link')}</div>`:''}
 </div><div class="railfoot"><div class="spread" style="margin-bottom:13px"><span class="dim">${same?'Package size':'Copy size'}</span><b class="num">${bytes(totalBytes(same?plan.nodes:plan.files))}</b></div>
 ${b(same||!plan.files.length?'Review report':'Review copy kit',same||!plan.files.length?'list':'folder','plan',[],'primary full')}<div class="tiny" style="text-align:center;margin-top:9px">No changes to either library</div></div>`
 $('#target').onchange=ev=>{target=ev.target.value;scenePage()}
}
const jewel=`<svg viewBox="0 0 120 102" fill="none"><defs>
<linearGradient id="face" x2=".8" y2=".9"><stop stop-color="#ffe6bd"/><stop offset=".5" stop-color="#ffad71"/><stop offset="1" stop-color="#ff7b38"/></linearGradient>
<linearGradient id="l" x2="1" y2=".3"><stop stop-color="#e5612a"/><stop offset="1" stop-color="#ffa465"/></linearGradient>
<linearGradient id="r" x2="1" y2=".25"><stop stop-color="#af4326"/><stop offset="1" stop-color="#fa823d"/></linearGradient>
<g id="slab" stroke-linejoin="round"><path d="M10 34 60 61 110 34v8L60 70 10 42Z" fill="url(#r)" stroke="#ff9353"/><path d="M10 34 60 61v9L10 42Z" fill="url(#l)"/><path d="M10 34 60 7 110 34 60 61Z" fill="url(#face)" stroke="#ffdcaf" stroke-width="1.15"/></g>
</defs><use href="#slab" y="27" opacity=".48"/><use href="#slab" y="14" opacity=".79"/><use href="#slab"/><path d="m40 34 20-11 20 11-20 11Z" stroke="#fff4db" stroke-width="1.6"/><path d="m51 34 9-5 9 5-9 5Z" fill="#fff4db"/></svg>`
function graphFrame(){
 const el=$('#visual');if(!el||!plan)return
 const direct=plan.nodes.filter(n=>!n.depth).length,indirect=plan.nodes.length-direct
 const over=Math.max(direct,indirect,Math.ceil(plan.nodes.length/2))>20
 const mode=over?'list':graphMode
 el.className='visual '+(mode==='map'?'mapMode':'')
 el.innerHTML=`<div class="mapbar"><span class="cap">Dependencies</span>${over?chip('Large scene · list view'):segments('map',[['map','Map','node'],['list','List','list']],mode)}</div>
 ${!plan.nodes.length?empty('No package paths found','This save has no recognized VAR references.','box'):mode==='map'?'<div id="graph"></div>':listGraph()}
 <div class="footmap"><div class="row legend">${Object.entries(parts()).filter(([,g])=>g.length).map(([k,g])=>`<span><i class="dot ${k}"></i>${states[k]}</span>`).join('')}</div><span class="tiny">${direct} direct &nbsp;·&nbsp; ${indirect} indirect</span></div>`
 if($('#graph'))drawGraph()
}
function listGraph(){return `<div class="scroll fill"><table class="table"><thead><tr><th style="width:45%">Package</th><th>Via</th><th>Size</th><th style="width:100px">Status</th></tr></thead><tbody>${[...plan.nodes].sort((x,y)=>Number(state(x)==='present')-Number(state(y)==='present')).map(n=>`<tr class="hover" ${a('node',n.uid)}><td><b>${E(n.uid)}</b></td><td>${n.depth?'Indirect':'Direct'}</td><td>${n.size?bytes(n.size):'—'}</td><td>${chip(states[state(n)],state(n))}</td></tr>`).join('')}</tbody></table></div>`}
function drawGraph(){
 const g=$('#graph');if(!g||!plan)return
 let W=g.clientWidth,H=g.clientHeight,x=W/2,y=H/2
 let l=plan.nodes.filter(n=>!n.depth),r=plan.nodes.filter(n=>n.depth)
 
 if(!r.length||Math.max(l.length,r.length)>Math.floor(H/37)){l=plan.nodes.slice(0,Math.ceil(plan.nodes.length/2));r=plan.nodes.slice(l.length)}
 if(Math.max(l.length,r.length)>H/32){g.innerHTML=`<div class="col" style="height:100%">${listGraph()}</div>`;return}
 const radius=Math.min(104,W*.14,H*.27)
 let links='',nodes='',rings=''
 const amber='#ffa36c'
 let idx=0,order=[]
 for(let i=0;i<6;i++){const rr=radius*(.96+i*.14);rings+=`<circle cx="${x}" cy="${y}" r="${rr}" stroke="#fa9b61" stroke-opacity="${i===0?.22:.1-i*.009}" ${i===1||i===4?'stroke-dasharray="2 7"':''}/>`}
 for(let i=0;i<72;i++){let k=i*Math.PI/36,u=Math.cos(k),v=Math.sin(k),q=radius*1.04,j=q+(i%6===0?6:2);rings+=`<path d="M${x+q*u} ${y+q*v}L${x+j*u} ${y+j*v}" stroke="#ff9959" opacity="${i%6===0?.6:.26}"/>`}
 for(let side of [-1,1]){
   let ar=side===-1?l:r
   let gap=Math.min((H-14)/ar.length,Math.max(57,H/9)),tw=Math.min(260,W*.29)
   ar.forEach((n,i)=>{
     let branch=i-(ar.length-1)/2,yy=y+branch*gap,rate=branch/(ar.length*.5),dx=Math.min(W*.037,32)*Math.pow(rate,2)
     let left=side===-1, endx=left?tw+12+dx-13:W-tw-12-dx+13
     let angle=rate*1.03,xx=x+side*radius*.94*Math.cos(angle),starty=y+radius*.94*Math.sin(angle)
     let color=state(n)==='present'?'#63978d':state(n)==='missing'?'#ff747c':amber
     let d=`M${endx} ${yy} C${endx+(xx-endx)*.52} ${yy},${endx+(xx-endx)*.46} ${starty},${xx} ${starty}`
     let alpha=state(n)==='present'?.49:.95
     links+=`<g id="c${idx}" opacity="${alpha}"><path d="${d}" stroke="${color}" stroke-width="${alpha>.6?1.9:1.15}" ${n.depth?'stroke-dasharray="4 4"':''}/><circle cx="${xx}" cy="${starty}" r="2" fill="${color}"/></g>`
     nodes+=`<button class="node ${left?'left':'right'} ${state(n)}" data-n="${idx}" title="${E(n.uid)} · ${states[state(n)]}${n.depth?' via '+E(n.parents[0]):' · Direct'}" style="${left?'left':'right'}:${12+dx}px;top:${yy}px;height:${Math.min(45,gap-1)}px;justify-content:flex-start" ${a('node',n.uid)}><span class="pin"></span><span class="ntext"><b class="ellipsis">${E(tidy(n.name))}</b><small class="ellipsis">${E(n.creator)} ${n.version!==''?'· v'+n.version:''}</small></span></button>`
     order.push(n);idx++
   })
 }
 g.innerHTML=`<svg class="links" viewBox="0 0 ${W} ${H}" fill="none"><defs><radialGradient id="glow"><stop stop-color="#7e4227" stop-opacity=".32"/><stop offset="1" stop-color="#351e13" stop-opacity="0"/></radialGradient></defs><circle cx="${x}" cy="${y}" r="${radius*1.95}" fill="url(#glow)"/>${rings}<circle cx="${x}" cy="${y}" r="${radius*.94}" fill="#1c1818" stroke="#7a4b35" stroke-width="1.3"/>${links}</svg>
 <button class="hub" style="transform:translate(-50%,-50%) scale(${radius/101})" title="Scene details" ${a('details')}>${jewel}<b>${count(plan.nodes.length,'package')}</b><span class="tiny">${bytes(totalBytes(plan.nodes))}</span></button>${nodes}`
 function highlight(n){
  let rel=new Set()
  if(n)rel=new Set([n.uid,...n.parents,...plan.nodes.filter(o=>o.parents.includes(n.uid)).map(o=>o.uid)])
  $$('.node').forEach((el,i)=>{
    const hit=rel.has(order[i].uid);el.classList.toggle('faded',n&&!hit);el.classList.toggle('hot',n&&hit)
    $('#c'+i).style.opacity=n?(hit?1:.12):''
  })
 }
 $$('.node').forEach((el,i)=>{el.onmouseenter=()=>highlight(order[i]);el.onmouseleave=()=>highlight(null);el.onfocus=el.onmouseenter;el.onblur=el.onmouseleave})
}
window.addEventListener('resize',()=>{if($('#graph'))drawGraph()})
const pathRows=xs=>xs.map(x=>`<div class="miniText mono">${E(x)}</div>`).join('')
function sceneInfo(){
 const s=scene(current),m=plan.stats
 modal('Scene details',`<div class="cap">${s.uid?'Package scene':'Saved scene'}</div><h3 class="copyable">${E(s.name)}</h3><div class="mono">${E(s.path)}${s.uid?'<br>'+E(s.rel):''}</div>
 ${m.persons.map(o=>`${rule}<h3>${E(o.id)} · ${E(o.character)}</h3><p>${count(o.morphs,'saved morph')} · ${count(o.clothing.length,'clothing item')} · ${count(o.hair.length,'hair item')}</p>${['clothing','hair','plugins'].map(k=>o[k].length?`<div class="sectionBody"><div class="cap">${k}</div>${pathRows(o[k])}</div>`:'').join('')}`).join('')}
 ${plan.notes.length||plan.local.length?rule:''}${plan.notes.map(t=>'<p style="overflow-wrap:anywhere">'+E(t)+'</p>').join('')}${pathRows(plan.contexts.map(x=>'SELF:/'+x))}
 ${plan.local.map(f=>`<div class="miniText"><span class="mono">${E(f.rel)}</span><br>Source ${f.source?'found':'absent'} · Target ${f.target?'found':'absent'}</div>`).join('')}
 ${rule}<div class="cap">Scene SHA-256</div><div class="mono">${E(plan.digest)}</div><p class="tiny">Counts reflect stored settings. Runtime scripts and appearance are untested.</p>`,
 b('Reveal file','folder','reveal',[s.path])+b('Compare this save','compare','compareThis',[],'primary'))
}
function nodeInfo(uid){
 const n=plan.nodes.find(x=>x.uid===uid),p=pkg(n.lib,n.uid)
 modal(n.uid,`<div class="row wrap">${chip(states[state(n)],state(n))}${chip(n.depth?'Indirect':'Direct')}${p?chip(bytes(p.size))+chip(p.license||'No license listed'):''}</div>${n.alerts.map(t=>'<p class="callout warn" style="margin-top:12px">'+E(t)+'</p>').join('')}
 ${rule}<div class="cap">Required by</div>${!n.depth?'<p>'+E(scene(current).name)+'</p>':''}${n.parents.map(v=>`<div>${b(v,'box','node',[v],'link')}</div>`).join('')}
 ${rule}<div class="cap">Match by library</div>
 <p>Requested &nbsp; <span class="mono">${E(n.requests.join(', '))}</span></p>
 <p>Source &nbsp; ${E(drive(scene(current).lib))} &nbsp; <span class="mono">${E(n.source||'No match')}</span><br>Target &nbsp; ${E(drive(target))} &nbsp; <span class="mono">${E(n.target||'No match')}</span></p>
 ${n.alternatives.length?'<p>Other versions on target</p>'+pathRows(n.alternatives):''}
 ${n.samples.length?rule+'<div class="cap">Scene references</div>'+pathRows(n.samples):''}
 ${p?rule+'<div class="cap">Indexed file</div><div class="mono">'+E(p.path)+'</div>':''}`,
 b('Copy ID','copy','copy',[uid])+(p?b('Package details','box','pkg',[n.lib,n.uid,'node'],'primary'):''))
}
function planText(){
 const s=scene(current)
 return ['SCENE RELAY  /  TRANSFER PLAN','',s.name,'Source    '+s.path,'Target    '+lib(target).path,'Scene SHA-256    '+plan.digest,'',
  count(plan.nodes.length,'package')+' checked by ID. Presence does not prove the file loads in VaM.','',...plan.reviews,...plan.notes,'',
  ...plan.nodes.flatMap(n=>[states[state(n)].padEnd(13)+n.uid+'   '+bytes(n.size)+'   '+n.license,'   Via '+(n.depth?n.parents.join(', '):'scene'),...n.alerts.map(t=>'   '+t)]),
  '','FILES TO STAGE    '+bytes(totalBytes(plan.files)),...plan.files.map(f=>f.rel),'','LOCAL REFERENCES',...plan.local.map(f=>f.rel+'   '+(f.target?'on target':'absent on target')),...plan.contexts.map(t=>'SELF:/'+t)].join('\r\n')
}
function reviewKit(){
 let needs=plan.nodes.filter(n=>state(n)!=='present'),ok=plan.files.length&&scene(current).lib!==target,partial=plan.reviews.length>0
 modal(ok?'Review copy kit':'Package report',`<p>${E(lib(scene(current).lib).path)}<br>→ ${E(lib(target).path)}</p>
 ${plan.reviews.map(m=>'<p class="callout warn">'+E(m)+'</p>').join('')}
 ${needs.length?'<h3>Package findings</h3>'+needs.map(nodeBtn).join(''):'<p>All recognized package IDs matched.</p>'}
 ${ok?rule+`<div class="spread"><h3>${count(plan.files.length,'file')} to stage</h3><b>${bytes(totalBytes(plan.files))}</b></div>${plan.files.map(f=>`<div class="miniText spread"><span class="mono">${E(f.rel)}</span><span style="flex-shrink:0">${bytes(f.size)}</span></div>`).join('')}<p>Choose a folder outside VaM. Relay creates a new subfolder, verifies each copy with SHA-256 and writes a checklist. Both libraries stay untouched.</p><div class="callout">Private use only. Existing packages, loose assets and dynamic plugin files are excluded. Inspect scripts before running them.</div>`:''}
 ${plan.notes.map(t=>'<p style="overflow-wrap:anywhere">'+E(t)+'</p>').join('')}${pathRows(plan.local.filter(x=>!x.target).map(x=>'Absent on target · '+x.rel))}`,
 b('Save report','export','exportPlan')+(ok?b(partial?'Stage partial kit…':'Choose folder…','folder','stage',[],'primary'):''),true)
}
Object.assign(route,{node:nodeInfo,stage:async()=>{
 let folder=await bridge('folder',{title:'Choose a staging folder outside VaM'});if(!folder)return
 let r=await bridge('kit',{folder,scene:current,target,sign:plan.sign},'Preparing copies')
 modal('Copy kit verified',`<div class="row green">${I('shield',22)} ${count(r.count,'file')} · ${bytes(r.size)} · SHA-256 matched</div><p class="mono">${E(r.path)}</p><p>Both VaM installations are unchanged. Check Transfer notes.txt before installing files.</p>`,b('Done',null,'close')+b('Open folder','folder','reveal',[r.path],'primary'))
}})
let diffQ='',category='',drev=0
function compareCard(id,side){
 const s=scene(id),stats=side==='before'?diff?.left:diff?.right
 return `<button class="compareBox" ${a('pick',side)}><span class="drive">${I('layers',20)}</span><div class="fill"><div class="cap">${side}</div><b class="ellipsis" title="${E(s.name)}">${E(s.name)}</b><div class="tiny ellipsis">${E(drive(s.lib))} &nbsp;·&nbsp; ${E(s.uid||date(s.mtime))}${stats?' &nbsp;·&nbsp; '+count(stats.morphs,'morph')+' &nbsp;·&nbsp; '+count(stats.clothing,'clothing item'):''}</div></div>${I('down',16)}</button>`
}
async function compareView(){
 let rev=++drev
 app.innerHTML=`<section class="page"><div class="spread"><h1>Compare saves</h1><div id="dExport"></div></div>
 <div class="row" style="margin:18px 0 19px" id="cards">${compareCard(before,'before')}${sq('compare','Swap scenes','swap')}${compareCard(after,'after')}</div>
 <div id="results" class="col fill" style="gap:0">${empty('Comparing saved settings…')}</div></section>`
 try{
 const data=await bridge('diff',{before,after})
 if(rev!==drev||!$('#results'))return
 diff=data
 $('#cards').innerHTML=compareCard(before,'before')+sq('compare','Swap scenes','swap')+compareCard(after,'after')
 $('#dExport').innerHTML=b('Save comparison','export','exportDiff')
 $('#results').innerHTML=`<div class="spread"><div><h2>${count(diff.total,'change')}</h2><div class="tiny" style="margin-top:4px">${diff.truncated?'Showing the first '+num(diff.changes.length)+' changes. ':''}${Object.keys(diff.counts).filter(k=>!diff.counts[k]).join(' · ')||'Every group'}${Object.values(diff.counts).includes(0)?' unchanged':' changed'}</div></div>${search('diffQ','Filter settings',diffQ,'/')}</div><div class="segmentline" id="cats"></div><div class="scroll fill" id="diffTbl"></div>`
 $('#diffQ').oninput=ev=>{diffQ=ev.target.value;diffRows()};diffRows()
 }catch(e){if($('#results'))$('#results').innerHTML=empty('Comparison unavailable',e.message+' Choose a different save above.','warn')}
}
function diffRows(){
 $('#cats').innerHTML=Object.entries({'':diff.total,...diff.counts}).filter(([k,n])=>n||!k).map(([k,n])=>b((k||'All')+'   '+n,null,'category',[k],category===k?'pill active':'pill')).join('')
 let q=diffQ.toLowerCase().trim()
 let rows=diff.changes.filter(c=>(!category||c.category===category)&&(!q||[c.label,c.before,c.after,c.category,c.atom,c.path,c.kind].join(' ').toLowerCase().includes(q)))
 let val=v=>v===null?'<span class="muted">—</span>':E(v)||'<i>Empty</i>'
 $('#diffTbl').innerHTML=rows.length?`<table class="table"><thead><tr><th style="width:14%">Category</th><th style="width:26%">Setting</th><th style="width:25%">Before</th><th style="width:25%">After</th><th>Type</th></tr></thead><tbody>${rows.map(c=>`<tr><td>${E(c.category)}</td><td title="${E(c.path)}"><b>${E(c.label)}</b><div class="tiny">${E(c.atom||'Scene')}</div></td><td class="mono">${val(c.before)}</td><td class="mono">${val(c.after)}</td><td>${chip(c.kind,{added:'present',removed:'missing',changed:'copy'}[c.kind])}</td></tr>`).join('')}</tbody></table>`:empty(diff.total?'No matching changes':'Saved settings match',diff.total?'Try clearing your search.':'No differences found in the compared fields.','check')
}
function diffText(){return ['SCENE RELAY  /  COMPARISON','',...([before,after].map((id,i)=>(i?'After   ':'Before  ')+scene(id).path+(scene(id).uid?' / '+scene(id).rel:''))),count(diff.total,'change'),Object.entries(diff.counts).map(([k,n])=>k+' '+n).join('   '),diff.truncated?'First '+diff.changes.length+' shown.':'','',...diff.changes.map(c=>[c.category,c.atom,c.label,c.kind,c.before??'—',c.after??'—',c.path].join('\t'))].join('\r\n')}
Object.assign(route,{compareThis:()=>{
 if(before===current)before=after
 after=current;diff=null;category='';diffQ='';return openView('compare')
},pick:side=>{
 modal('Choose the '+side+' scene',search('pickQ','Search saves, packages or creators')+'<div id="picklist" style="margin-top:12px"></div>')
 function filter(){let q=$('#pickQ').value.toLowerCase();let ss=db.scenes.filter(s=>(s.name+' '+s.uid+' '+s.rel+' '+drive(s.lib)).toLowerCase().includes(q))
 $('#picklist').innerHTML=ss.map(s=>sceneBtn(s,'setPair',side)).join('')||empty('No matches')}
 $('#pickQ').oninput=filter;$('#pickQ').focus();filter()
},setPair:(id,side)=>{if(side==='before')before=id;else after=id;diff=null;category='';diffQ='';close();return compareView()},
 swap:()=>{[before,after]=[after,before];diff=null;return compareView()},category:k=>{category=k;diffRows()}})
let pkgQ='',pkgLib='',pkgMode='all',pkgSort='recent',pkgLimit=120,checked=new Map()

let latestDuplicates=[]
Object.assign(route,{dupes:async()=>{
 const r=await bridge('duplicates',{lib:pkgLib},'Comparing duplicate IDs')
 latestDuplicates=r
 const matched=r.filter(x=>x.state==='identical'),unpacked=r.filter(x=>x.state==='same files'),different=r.filter(x=>x.state==='different')
 const summary=`<div class="spread"><div><div class="figure">${matched.length} <small>of ${r.length}</small></div><div class="tiny">Byte-identical archives</div></div><div><div class="figure">${bytes(totalBytes(matched))}</div><div class="tiny">Size of matching copies</div></div></div>`
 const list=r.sort((x,y)=>Number(x.state==='identical')-Number(y.state==='identical')).map(x=>`<div class="miniText"><div class="spread"><b class="copyable">${E(x.uid)}</b>${chip(x.state,['identical','same files'].includes(x.state)?'present':x.state==='different'?'missing':'copy')}</div><div class="spread"><span class="mono">${E(x.indexed)}</span>${sq('folder','Reveal indexed file','reveal',x.indexed)}</div><div class="spread"><span class="mono">${E(x.path)}</span>${sq('folder','Reveal second file','reveal',x.path)}</div><span class="tiny copyable">${E(x.detail)}</span></div>`).join('')
 modal('Duplicate package IDs',summary+`<div class="callout ${different.length?'warn':''}" style="margin:16px 0">${different.length?count(different.length,'pair')+' with different contents. Keep both until you know which version each scene uses.':'Checks compare file sizes and SHA-256 digests.'} ${unpacked.length?count(unpacked.length,'folder')+' matched unpacked archive contents. ':''}No files have been modified.</div>`+list,b('Save comparison','export','saveDupes'),true)
},saveDupes:()=>route.save('Duplicate packages.txt',['SCENE RELAY    /    DUPLICATE PACKAGE IDs','',...latestDuplicates.flatMap(x=>[x.uid+'    '+x.state.toUpperCase(),x.indexed,x.path,x.detail,''])].join('\r\n'))})
function findings(){return db.libs.flatMap(l=>l.issues.map(x=>({...x,lib:l.id})))}
function packageView(){
 const issues=findings()
 app.innerHTML=`<section class="page"><div class="spread"><div><h1>Packages</h1><div class="tiny" style="margin-top:7px">${num(db.packages.length)} indexed &nbsp;·&nbsp; ${bytes(totalBytes(db.packages))} &nbsp;·&nbsp; ${num(db.scenes.filter(x=>x.uid).length)} bundled scenes</div></div><div class="row">${issues.some(x=>x.kind==='duplicate')?b('Check duplicates','compare','dupes'):''}${b('Save findings','export','saveIssues')}</div></div>
 <div class="toolbar row">${search('pQ','Find a package or creator',pkgQ,'/')}<select id="pLib">${libOptions(pkgLib)}</select><select id="pSort" ${pkgMode==='issues'?'disabled':''}>${[['recent','Newest'],['size','Largest'],['name','Name'],['deps','Most dependencies']].map(([k,v])=>opt(k,v,pkgSort)).join('')}</select><div class="fill"></div>${segments('pkgMode',[['all','All packages'],['issues','Findings  '+issues.length,'warn']],pkgMode)}</div><div id="pRows" class="scroll fill"></div></section>`
 $('#pQ').oninput=e=>{pkgQ=e.target.value;pkgLimit=120;packageRows()};$('#pLib').onchange=e=>{pkgLib=e.target.value;pkgLimit=120;packageRows()};$('#pSort').onchange=e=>{pkgSort=e.target.value;packageRows()};packageRows()
}
function packageRows(keep=false){
 const q=pkgQ.toLowerCase().trim(),el=$('#pRows'),old=el.scrollTop
 if(pkgMode==='issues'){
  let issues=findings().filter(x=>(!pkgLib||pkgLib===x.lib)&&[x.kind,x.path,x.detail].join(' ').toLowerCase().includes(q)).sort((x,y)=>Number(y.kind==='metadata')-Number(x.kind==='metadata'))
  el.innerHTML=issues.length?`<table class="table"><thead><tr><th style="width:15%">Finding</th><th style="width:35%">File</th><th>Details</th><th style="width:80px"></th></tr></thead><tbody>${issues.map(x=>`<tr><td>${chip(x.missing?'missing':tidy(x.kind),x.kind==='metadata'?'fail':x.missing?'copy':'review')}</td><td><b>${E(x.path.split('\\').pop())}</b><div class="tiny">${E(drive(x.lib))}</div></td><td>${E(x.detail)}</td><td>${sq('folder','Show in Explorer','reveal',x.path)}</td></tr>`).join('')}</tbody></table>`:empty('No matching findings','This view covers indexing issues. Run Verify archive on a package for content checks.','check')
 }else{
  let pk=db.packages.filter(p=>(!pkgLib||pkgLib===p.lib)&&[p.uid,tidy(p.name),p.license].join(' ').toLowerCase().includes(q))
  pk.sort((p,r)=>({recent:r.mtime-p.mtime,size:r.size-p.size,deps:r.deps-p.deps}[pkgSort]??p.uid.localeCompare(r.uid)))
  el.innerHTML=pk.length?`<table class="table"><thead><tr><th style="width:35%">Package · ${num(pk.length)}</th><th style="width:10%">Library</th><th>Size</th><th>License</th><th>Direct deps</th><th>Scenes</th><th>Index</th></tr></thead><tbody>${pk.slice(0,pkgLimit).map(p=>`<tr class="hover" ${a('pkg',p.lib,p.uid)}><td><button class="link" style="color:#e7e9ef;font-weight:550">${E(p.uid)}</button><div class="tiny">${E(date(p.mtime))}</div></td><td>${chip(drive(p.lib))}</td><td>${bytes(p.size)}</td><td>${E(p.license||'—')}</td><td>${num(p.deps)}</td><td>${num(p.scenes)}</td><td>${p.error?chip('Review','fail'):p.loose?chip('Folder'):checked.has(p.path)?chip(checked.get(p.path).status,checked.get(p.path).status):'<span class="tiny">Indexed</span>'}</td></tr>`).join('')}</tbody></table>${pk.length>pkgLimit?`<div style="padding:18px;text-align:center">${b('More packages','down','morePkg')}</div>`:''}`:empty('No packages found','Try a different search.','search')
 }
 el.scrollTop=keep?old:0
}
async function packageInfo(l,u,from=''){
 const p=pkg(l,u),r=await bridge('inspect',{lib:l,uid:u})
 let link=x=>`<div class="miniText">${b(x,'box','pkg',[l,x],'link')}</div>`
 modal(p.uid,`<div class="row wrap">${[drive(l),bytes(p.size),p.license||'No license listed',p.loose?'Folder':'VAR archive'].map(t=>chip(t)).join('')}</div><p class="mono">${E(p.path)}</p>
 ${p.error?'<div class="callout error">'+E(p.error)+'</div>':''}
 ${checked.has(p.path)?'<div style="margin:12px 0">'+b('Last check · '+checked.get(p.path).status,'shield','showVerify',[l,u],'link')+'</div>':''}
 <div class="callout">Indexing checks package metadata. Verify archive reads the files and checks literal references, CRCs and SHA-256.</div>
 ${r.scenes.length?'<h3>Bundled scenes</h3>'+r.scenes.map(id=>sceneBtn(scene(id))).join(''):''}
 <h3>Direct dependencies · ${r.deps.length}</h3>${r.deps.map(d=>d.uid?link(d.uid)+(d.ref!==d.uid?'<div class="tiny">Requested '+E(d.ref)+'</div>':''):`<div class="miniText red">${E(d.ref)} · missing</div>`).join('')}
 ${r.versions.length>1?'<h3>Other installed versions</h3>'+r.versions.filter(x=>x!==u).map(link).join(''):''}
 <h3>Required by · ${r.used.length}</h3><p class="tiny">Direct declarations in this library’s package metadata. Loose saves and runtime scripts are excluded.</p>${r.used.map(link).join('')}`,
 b('Show in Explorer','folder','reveal',[p.path])+b('Copy ID','copy','copy',[u])+(!p.loose?b('Verify archive','shield','verify',[l,u],'primary'):''),true,from==='node'?()=>nodeInfo(u):null)
}
function showVerify(l,u){
 const p=pkg(l,u),r=checked.get(p.path)
 modal('Archive check',`<div class="spread"><b class="copyable">${E(p.uid)}</b>${chip(r.status.toUpperCase(),r.status)}</div>
 ${r.checks.map(x=>`<div class="miniText" style="padding:13px 0"><div class="spread"><b>${E(x.label)}</b>${chip(x.status,x.status)}</div><div class="tiny">${E(x.detail)}</div></div>`).join('')}
 ${r.issues.length?'<h3>Findings</h3>':''}${r.issues.map(x=>`<div class="miniText"><div class="${x.level==='error'?'red':'orange'}">${E(x.detail)}</div><span class="mono">${E(x.path)}</span></div>`).join('')}
 ${r.refs.length?'<h3>External IDs in files</h3>':''}${r.refs.map(x=>`<details class="miniText"><summary style="cursor:pointer">${E(x.uid)} &nbsp; ${chip(x.declared?'Declared':'Check',x.declared?'present':'review')}</summary>${pathRows(x.files)}</details>`).join('')}
 <h3>SHA-256</h3><div class="mono">${E(r.sha256||'Unavailable')}</div>`,
 (r.sha256?b('Copy SHA-256','copy','copy',[r.sha256]):'')+b('Save check','export','saveCheck',[l,u],'primary'),true,()=>packageInfo(l,u))
}
Object.assign(route,{pkgMode:k=>{pkgMode=k;pkgLimit=120;packageView()},morePkg:()=>{pkgLimit+=120;packageRows(true)},pkg:packageInfo,showVerify,
 verify:async(l,u)=>{let r=await bridge('verify',{lib:l,uid:u},'Checking archive');checked.set(pkg(l,u).path,r);showVerify(l,u);if($('#pRows'))packageRows(true)},
 saveCheck:(l,u)=>route.save('Archive check.json',JSON.stringify(checked.get(pkg(l,u).path),null,2)),
 saveIssues:()=>route.save('Library findings.txt',['SCENE RELAY   /   INDEX FINDINGS','',...findings().map(x=>x.kind+'   '+x.path+'\r\n'+x.detail+'\r\n')].join('\r\n')),
 libraries:()=>modal('Your libraries',db.libs.map(l=>`<div class="row"><span class="drive">${I('drive',21)}</span><div class="fill"><h3>${E(l.label)} &nbsp; ${E(l.name)}</h3><div class="tiny">${l.online?count(l.count,'package')+' · '+bytes(l.size)+' · '+count(l.issues.length,'finding'):'Offline'}</div></div>${sq('folder','Open library','reveal',l.path)}${sq('close','Forget library','forget',l.id)}</div><p class="mono">${E(l.path)}</p>${rule}`).join('')+'<div class="callout">Relay indexes AddonPackages and Saves/scene. Forgetting a library removes it from this list only. Press F5 to rescan.</div>',b('Rescan','refresh','refresh')+b('Add library…','plus','addLib',[],'primary')),
 addLib:async()=>{const folder=await bridge('folder',{title:'Choose a VaM installation'});if(folder)await refresh('add',{folder})},
 forget:id=>modal('Forget this library?',`<p class="mono">${E(lib(id).path)}</p><p>Its files will remain on disk. You can add it again at any time.</p>`,b('Cancel',null,'libraries')+b('Forget library',null,'removeLib',[id],'primary')),
 removeLib:id=>refresh('remove',{lib:id}),
 help:()=>modal('Scene Relay',`<div class="row">${logo(32)}<div><h3>VaM library tools</h3><div class="tiny">Version 1.0 · Local desktop edition</div></div></div>${rule}
 <h3>Check a scene</h3><p>Choose a save or a scene inside a VAR. Use the target menu to check it against another library or its own source. Solid lines represent direct package references. Dashed lines represent dependencies from installed package manifests. Hover to highlight related packages. Click one to see what requires it.</p>
 <h3>How matching works</h3><p>Exact versions stay pinned. Latest and minimum requests use the newest matching target version, falling back to the source. Matches check IDs, not identical file contents. A different file size gets flagged. Missing manifests and references assembled by plugins can hide more dependencies. Test in VaM before relying on a transfer.</p>
 <h3>Make a private copy kit</h3><p>Review the plan, then choose a separate folder. A kit contains the loose save and optional preview, plus available missing VARs. It excludes installed matches, loose Custom files and unpacked folders. Relay verifies the copies and never installs them. Check permissions before sharing any files.</p>
 <h3>Compare and verify</h3><p>Compare pairs saved settings by ID and groups vector changes together. Stored morph counts include zero values. Click a package to check its archive. No scene, plugin or bundled code is run.</p><h3>Shortcuts</h3><p>Ctrl+F or / to search · F5 to refresh · Esc to close a dialog.</p><p class="tiny">The metadata cache and runtime stay under LocalAppData\\SceneRelay. Third-party notices are included in the runtime folder.</p>`,b('Done','check','close',[],'primary'),true)
})
$('#brand').innerHTML=logo(32)+'<span>Scene <em>Relay</em></span>'
$('#splash').innerHTML=logo(56)
refresh().catch(error)
