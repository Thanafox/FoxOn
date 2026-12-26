const $=s=>document.querySelector(s), app=$('#app'), modal=$('#modal'), query=$('#query')
const icons={
 search:'M20.5 20.5 16 16 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0',
 moon:'M20.6 14A9 9 0 0 1 10 3.4 9 9 0 1 0 20.6 14Z',
 sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5',
 down:'m6 9 6 6 6-6',prev:'m15 6-6 6 6 6',next:'m9 6 6 6-6 6',
 save:'M6 3h12a1 1 0 0 1 1 1v17l-7-4.5L5 21V4a1 1 0 0 1 1-1Z',
 export:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
 calendar:'M6 5h12q3 0 3 3v10q0 3-3 3H6q-3 0-3-3V8q0-3 3-3M3 10h18M8 3v4m8-4v4',
 filter:'M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0M17 17a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
 sort:'M3 6h10M3 11h7M3 16h4M17 4v16m-4-4 4 4 4-4',
 spark:'M10 3Q11 12 19 12Q11 13 10 21Q9 13 1 12Q9 11 10 3ZM19 2v6M16 5h6',
 arrow:'M6 18 18 6M6 6h12v12',close:'M6 6l12 12M6 18 18 6',
 trend:'m2 17 7-7 4 4 8-9m-6 0h6v6',
 file:'M5 3h10l4 4v14H5zM14 3v6h5M9 13h6m-6 4h4',
 tick:'m5 12 5 5 9-10',read:'M3 12Q12-3 21 12Q12 27 3 12M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
}
const icon=(id,size=18)=>`<svg aria-hidden="true" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[id]}"/></svg>`
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const cats=['技术新闻','开源项目','科研论文','社区热点'], colors=['#fc614c','#5b89ec','#9973e9','#eeb043']
const store=(k,v)=>localStorage.setItem('tr-'+k,JSON.stringify(v))
const load=(k,v)=>JSON.parse(localStorage.getItem('tr-'+k)||'null')??v
let saved=load('saved',{}),read=load('read',{}), dark=load('dark',false), timer
let reports=[],errors=[],report,slide=0,tab='全部',sort='推荐优先',filter={},available=[],leads=[],page='home',revision=0
function theme(){
 document.documentElement.classList.toggle('dark',dark)
 $('#theme').innerHTML=icon(dark?'sun':'moon',21)
}
theme()
$('#theme').onclick=()=>{dark=!dark;store('dark',dark);theme()}
$('.search i').innerHTML=icon('search')
function notify(msg){
 clearTimeout(timer);$('#toast').textContent=msg;$('#toast').className='show'
 timer=setTimeout(()=>$('#toast').className='',2200)
}
function reset(){
 tab='全部';query.value='';filter={};slide=0;sort='推荐优先'
}
async function get(url){
 const r=await fetch(url)
 if(!r.ok)throw Error('读取失败')
 return r.json()
}
async function route(){
 const n=++revision
 modal.close();reset()
 const [view,name]=location.hash.slice(1).split('/')
 if(view==='track'){location.replace('#focus');return}
 page=['history','saved','focus'].includes(view)?view:'home'
 try{
  const a=await get('/api/archive')
  if(n!==revision)return
  reports=a.reports;errors=a.errors
  if(page==='home'&&reports.length){
   const selected=reports.find(r=>r.name===name)||reports[0]
   const data=await get('/api/report/'+selected.name)
   if(n!==revision)return
   report=data
   leads=data.leads.map(url=>data.items.find(x=>x.url===url)).filter(Boolean)
   if(!leads.length)leads=data.items.slice(0,3)
   leads.sort((a,b)=>cats.indexOf(a.cat)-cats.indexOf(b.cat))
   }else if(page==='focus'){
   const dates=new Set(),recent=[]
   for(const r of reports){
    const d=r.date.slice(0,10)
    if(!dates.has(d)){dates.add(d);recent.push(r)}
    if(recent.length===7)break
   }
   const data=await Promise.all(recent.map(r=>get('/api/report/'+r.name)))
   if(n!==revision)return
   days=recent.length
   pool=[...new Map(data.reverse().flatMap(d=>d.items.map(x=>[x.url,x]))).values()].reverse()
   report=null
  }else report=null
  query.placeholder=page==='history'?'搜索日期或版本...':page==='focus'?'搜索话题...':'搜索情报...'
  window.scrollTo(0,0);draw()
 }catch(e){app.innerHTML='<section class="empty">无法读取日报，请检查本地服务后刷新页面。<button data-act="retry">重新加载</button></section>';console.error(e)}
}
window.onhashchange=route
const artwork=$('#forest').innerHTML
let following=load('following',[]), pool=[], groups=[], groupItems=[], days=0
const topicSymbols={
 '智能体':'M6 7h12q3 0 3 3v7q0 3-3 3H6q-3 0-3-3v-7q0-3 3-3M12 3v4M8 12v2m8-2v2M10 17h4M1 12v3m22-3v3',
 '科研':'M8 3h8M10 3v7L4 20h16l-6-10V3M8 14h8',
 '大模型':'m12 2 9 5v10l-9 5-9-5V7l9-5zm-9 5 9 5 9-5m-9 5v10',
 'AI 编程':'m7 7-5 5 5 5M17 7l5 5-5 5m-3-14-4 18',
 '人工智能':icons.spark,
 Claude:'M12 2v20M2 12h20M5 5l14 14M5 19 19 5M3 8l18 8M8 21l8-18M8 3l8 18M3 16l18-8',
 default:'M4 6h16M4 12h16M4 18h16M10 3 7 21M17 3l-3 18'
}
const trailIcon='<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><ellipse cx="4" cy="10" rx="2.2" ry="3.1" transform="rotate(-25 4 10)"/><ellipse cx="20" cy="10" rx="2.2" ry="3.1" transform="rotate(25 20 10)"/><ellipse cx="9" cy="6" rx="2.2" ry="3.2"/><ellipse cx="15" cy="6" rx="2.2" ry="3.2"/><path d="M5 18c0-2 4-8 7-8s7 6 7 8-2 4-4 3q-3-1-6 0c-2 1-4-1-4-3"/></svg>'
function topicIcon(name){
 const path=topicSymbols[name]
 return '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+(typeof path==='string'?path:topicSymbols.default)+'"/></svg>'
}
function topicGroups(items){
 const terms=new Map()
 const include=s=>{if(!terms.has(s.toLowerCase()))terms.set(s.toLowerCase(),s)}
 following.forEach(include)
 for(const x of items){
  x.tags.forEach(include)
  for(const term of (x.title+' '+x.summary).match(/(?<![A-Za-z0-9])[A-Z][A-Za-z0-9]{2,}/g)||[]){
   if(!/^(The|Ask|Can|For|How|Are|And|That|This|From|With|Does|Their|Own|What|Its|Our|Your|New|Use|Windows|MacOS|Linux|Code|Using|Under|You|Has|Why)$/i.test(term))include(term)
  }
 }
 return [...terms.values()].map(name=>{
  const needle=name.toLowerCase()
  const followed=following.includes(name)
  const hits=items.filter(x=>{
   if(x.tags.includes(name))return true
   const text=[x.title,x.summary,x.detail,x.source,...x.tags].join(' ').toLowerCase()
   if(!followed && /^[a-z0-9]+$/.test(needle)){
    return text.split(/[^a-z0-9]+/).includes(needle)
   }
   return text.includes(needle)
  })
  const sources=[...new Set(hits.map(x=>x.source))]
  return {name,followed,hits,sources}
 }).filter(g=>g.followed||g.sources.length>1)
 .sort((a,b)=>Number(b.followed)-Number(a.followed)||b.sources.length-a.sources.length||b.hits.length-a.hits.length)
}
function topicRows(list){
 return list.map(g=>{
  const i=groups.indexOf(g),n=g.hits.length
  return `<div class="topic"><button data-group="${i}"><span class="symbol hue${i%4}">${topicIcon(g.name)}</span><span><strong>${esc(g.name)}</strong><small>${n?n+' 条情报 · '+g.sources.length+' 个来源':'暂无匹配情报'}</small></span></button>
  <button class="follow ${g.followed?'following':''}" data-follow="${i}" aria-label="${g.followed?'取消聚焦':'Fox on'} ${esc(g.name)}" title="${g.followed?'取消聚焦':'Fox on'} ${esc(g.name)}" aria-pressed="${g.followed}">${g.followed?'ON':'+'}</button></div>`
 }).join('')
}
function sidebar(){
 return `<section class="watch"><div class="row"><h2>${trailIcon}焦点话题</h2><a href="#focus">查看全部 ${icon('next',14)}</a></div>
 ${topicRows(groups.slice(0,4))||'<p>本期尚无跨来源话题</p>'}
 <button class="custom" data-act="add">＋ 添加焦点</button></section>`+overview()
}
function trackPage(q){
 const list=groups.filter(g=>g.name.toLowerCase().includes(q))
 const pinned=list.filter(g=>g.followed),other=list.filter(g=>!g.followed)
 return `<div class="trackinfo">已汇总最近 ${days} 份日报 · 去重后 ${pool.length} 条情报 · 每天只取最新版</div>
 <section class="watch"><div class="row"><h2>${trailIcon}正在聚焦</h2></div>
 <form class="foxline"><label for="focusInput">Fox on</label><input type="text" id="focusInput" maxlength="40" placeholder="你想聚焦什么？例如 MCP、智能体、Claude" required><button class="btn primary">＋ 添加焦点</button></form>
 <div class="topicgrid">${topicRows(pinned)||'<p>'+(q?'没有匹配的焦点。':'输入关键词或点击下方的「＋」，把感兴趣的话题放到这里。')+'</p>'}</div></section>
 <section class="watch"><h2>跨来源话题</h2><p>按来源数量排序，点击话题对照不同来源的报道。共同提及不代表观点相同。</p>
 <div class="topicgrid">${topicRows(other)||'<p>暂无匹配的话题</p>'}</div></section>`
}
function compare(i){
 const g=groups[i]
 groupItems=g.hits
 const unread=g.hits.filter(x=>!read[x.url]).length
 popup('<span class="focusword">Fox on</span>'+esc(g.name),`<div class="comparemeta">${g.hits.length} 条情报 · ${g.sources.length} 个来源 · ${unread} 条未读<button data-follow="${i}" class="btn">${g.followed?'取消聚焦':'＋ 聚焦'}</button></div>
 ${g.sources.map(s=>`<h4>${esc(s)}</h4>`+g.hits.filter(x=>x.source===s).map(x=>`<button class="match" data-match="${groupItems.indexOf(x)}"><b>${esc(x.title)}</b><small>${x.time} · ${esc(x.cat)}${read[x.url]?' · 已读':''}</small><p>${esc(x.summary)}</p></button>`).join('')).join('')||'<p>本次范围内还没有匹配的情报。</p>'}`)
}
function addTopic(){
 popup('添加焦点','<form><label>Fox on<input type="text" maxlength="40" placeholder="例如 Claude、MCP、知识库" required></label><p>从日报标题、摘要、标签、来源和项目说明中查找，不区分大小写。焦点保存在此浏览器。</p><div class="bottom"><button type="button" data-act="close">取消</button><button class="btn primary">开始聚焦</button></div></form>')
 const form=modal.querySelector('form')
 form.querySelector('input').focus()
 form.onsubmit=submitTopic
}
function submitTopic(e){
 e.preventDefault()
 const input=e.currentTarget.querySelector('input')
 const word=input.value.trim()
 if(!word){input.value='';input.focus();return}
 const prior=groups.find(g=>g.name.toLowerCase()===word.toLowerCase())
 if(!prior?.followed)following.unshift(prior?.name||word)
 store('following',following);query.value='';modal.close();refresh()
 notify(prior?.followed?'已在我的焦点中':'Fox on '+word)
}
function hero(){
 const x=leads[slide]
 if(!x)return ''
 const title=x.cat==='技术新闻'?x.title.split(/[：｜|]/)[0]:x.title
 return `<article class="hero">${artwork}
 <div class="featured">${icon('spark',19)}焦点精选<span>${String(slide+1).padStart(2,'0')} / 0${leads.length}</span></div>
 <button class="headline" data-act="lead" title="${esc(x.title)}">${esc(title)}</button>
 <p>${esc(x.summary||x.tip)}</p>
 <div class="herofoot"><button data-act="lead">阅读详情 ${icon("arrow",16)}</button>${logo(x)} ${esc(x.source)}<b>·</b>${x.time.slice(5).replace('-','/')}</div>
 <div class="pager"><button aria-label="上一条" data-act="prev">${icon('prev',17)}</button><button aria-label="下一条" data-act="next">${icon('next',17)}</button></div>
 </article>`
}
function overview(){
 const counts=cats.map(c=>report.items.filter(x=>x.cat===c).length)
 return `<section class="overview"><div class="row"><h2>情报概览</h2><button class="muted" data-act="sources">近 ${report.hours} 小时 ${icon('next',14)}</button></div>
 <div class="nums">${[[report.count,'采集条目'],[report.items.length,'精选情报'],[report.sources.length,'信息源']].map(([n,l])=>`<div><strong>${n}</strong>${l}</div>`).join('')}</div>
 <div class="stack">${counts.map((n,i)=>n?`<span style="flex:${n};background:${colors[i]}"></span>`:'').join('')}</div>
 <div class="legend">${cats.map((c,i)=>`<button data-cat="${c}"><i style="background:${colors[i]}"></i>${c}<b>${counts[i]}</b></button>`).join('')}</div></section>`
}
function logo(x){
 const s=x.source
 const gh='<svg width="70%" height="70%" viewBox="0 0 24 24" fill="currentColor"><path d="M12 1a11 11 0 0 0-3.48 21.43c.55.1.75-.24.75-.53v-2.07c-3.06.66-3.7-1.3-3.7-1.3-.5-1.27-1.22-1.61-1.22-1.61-.99-.68.08-.67.08-.67 1.11.08 1.7 1.14 1.7 1.14.98 1.68 2.57 1.19 3.2.91.1-.71.38-1.19.7-1.46-2.44-.28-5-1.22-5-5.44 0-1.2.43-2.18 1.13-2.95-.11-.28-.49-1.4.11-2.91 0 0 .93-.3 3.03 1.13a10.63 10.63 0 0 1 5.51 0c2.1-1.43 3.02-1.13 3.02-1.13.61 1.51.23 2.63.12 2.91.7.77 1.13 1.75 1.13 2.95 0 4.23-2.57 5.16-5.02 5.43.4.34.75 1.01.75 2.04v3.03c0 .29.2.64.76.53A11 11 0 0 0 12 1Z"/></svg>'
 const [bg,mark]=s==='Hacker News'?['#ff6a12','Y']:x.cat==='开源项目'?['#24262b',gh]:s==='IT之家'?['#e92930','IT']:s==='HF Papers'?['#fff4c9','🤗']:s==='量子位'?['#2462ee','Q']:['#356fa0',esc(s[0])]
 return `<span class="logo" style="background:${bg}">${mark}</span>`
}
function dateName(d){const [y,m,day]=d.slice(0,10).split('-');return y+'年'+Number(m)+'月'+Number(day)+'日'}
function draw(){
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+page))
 let home=page==='home',hist=page==='history'
 const latest=report&&reports[0].name===report.name
 const today=report&&new Date(report.date.slice(0,10)+'T00:00').toDateString()===new Date().toDateString()
 const title=page==='focus'?'我的焦点':hist?'历史日报':home?(latest?(today?'今日情报':'最新情报'):'往期情报'):'我的收藏'
 app.innerHTML=`<div class="top"><h1>${title}</h1>${report?`<span class="status"><i></i>${report.date.slice(-5)} 更新</span>
 <div class="actions"><button class="btn" data-act="dates">${icon('calendar',17)}${dateName(report.date)} ${icon('down',14)}</button><a class="btn primary" href="/download/${report.name}" download>${icon('export',17)} 导出日报</a></div>`:`<span class="muted">${hist?reports.length+' 份':home||page==='focus'?'':Object.keys(saved).length+' 条'}</span>`}</div>
 ${errors.length?'<div class="warn">未能解析 '+esc(errors.join('、'))+'</div>':''}
 <div id="summary"></div><div id="layout"><div id="feed"></div><div id="side"></div></div>`
 refresh()
}
function refresh(){
 const q=query.value.trim().toLowerCase()
 const show=report&&leads.length&&!q&&page==='home'
 groups=topicGroups(page==='focus'?pool:report?.items||[])
 $('#summary').innerHTML=show?hero():''
 $('#side').innerHTML=report?sidebar():''
 $('#layout').classList.toggle('split',!!report)
 if(page==='focus'){$('#feed').innerHTML=trackPage(q);$('.foxline').onsubmit=submitTopic;return}
 $('#summary').hidden=!show
 if(page==='history'){
  $('#feed').innerHTML=archives(q);return
 }
 const base=(page==='saved'?Object.values(saved).reverse():report?.items||[]).filter(x=>
  [x.title,x.source,x.summary,...x.tags,x.detail,x.cat].join(' ').toLowerCase().includes(q))
 const rows=base.filter(x=>(tab==='全部'||x.cat===tab)&&(!filter.source||x.source===filter.source)&&(!filter.tag||x.tags.includes(filter.tag))&&(!filter.unread||!read[x.url]))
 if(sort==='推荐优先')rows.sort((a,b)=>b.score-a.score)
 else if(sort==='最新发布')rows.sort((a,b)=>b.time.localeCompare(a.time))
 available=rows
 const active=filter.source||filter.tag||filter.unread
 $('#feed').innerHTML=`<section class="list"><div class="tools"><div class="tabs">${['全部',...cats].map(c=>`<button data-cat="${c}" class="${tab===c?'selected':''}">${c}<small>${c==='全部'?base.length:base.filter(x=>x.cat===c).length}</small></button>`).join('')}</div>
 <div class="controls"><label>${icon('sort',17)}<select aria-label="情报排序" id="sort">${['推荐优先','最新发布',page==='saved'?'收藏顺序':'日报顺序'].map(s=>`<option ${sort===s?'selected':''}>${s}</option>`).join('')}</select>${icon('down',14)}</label>
 <button data-act="filter" class="${active?'accent':''}">${icon('filter',17)} 筛选</button></div></div>
 ${active?`<div class="filters">${esc([filter.tag,filter.source,filter.unread?'未读':''].filter(Boolean).join(' · '))} · ${rows.length} 条 <button data-act="clear">清除筛选 ×</button></div>`:''}
 ${rows.map(row).join('')||`<div class="empty">${q||active||tab!=='全部'?'没有符合条件的情报':page==='saved'?'点击情报右侧的书签，就能在这里找到它。':'暂无精选情报'}<button data-act="clear">${page==='saved'&&!base.length&&!q?'浏览情报':'重置筛选'}</button></div>`}</section>`
 $('#sort').onchange=e=>{sort=e.target.value;refresh()}
}
function bookmark(x,i){
 return `<button class="bookmark ${saved[x.url]?'on':''}" data-save="${i}" title="${saved[x.url]?'取消收藏':'收藏'}" aria-pressed="${!!saved[x.url]}">${icon('save',20)}</button>`
}
function row(x,i){
 return `<article class="item ${read[x.url]?'seen':''}">${logo(x)}<div class="story"><div class="meta">${esc(x.source)} <span class="badge b${cats.indexOf(x.cat)}">${esc(x.cat)}</span><b>·</b>${x.time.slice(5).replace('-','/')} ${read[x.url]?'<span>已读</span>':''}</div>
 <button class="title" data-detail="${i}">${esc(x.title)}</button><p>${esc(x.summary||x.tip)}</p>
 </div><aside><span class="score" title="推荐分 ${x.score} / 100">${icon('trend',16)}${x.score}</span>${bookmark(x,i)}</aside></article>`
}
function archives(q=''){
 return '<section class="list">'+(reports.filter(r=>(r.date+r.mode+r.name).toLowerCase().includes(q)).map(r=>`<div class="archive">${icon('file',24)}<a href="#home/${r.name}" data-name="${r.name}">${dateName(r.date)}　${r.date.slice(-5)}<p>${r.hours} 小时 · ${r.total} 条精选 · ${esc(r.mode)}</p></a><a href="/download/${r.name}" title="导出日报" download>${icon('export')}</a></div>`).join('')||'<section class="empty">没有匹配的日报</section>')+'</section>'
}
function popup(title,html){
 modal.innerHTML=`<div class="row"><h2>${title}</h2><button aria-label="关闭" data-act="close">${icon('close',21)}</button></div>${html}`
 if(!modal.open)modal.showModal()
}
let current
function details(x){
 current=x
 read[x.url]=true;store('read',read)
 popup(esc(x.cat),`<div class="meta">${logo(x)} ${esc(x.source)} · ${x.time}</div><h3>${esc(x.title)}</h3>
 <div class="meta"><span class="accent">推荐分 ${x.score}</span>  ${esc(x.detail)}</div>
 ${x.summary?`<h4>${esc(x.label)}</h4><p>${esc(x.summary)}</p>`:''}
 <h4>关注方向 · ${esc(x.tags.join(' / '))}</h4><p>${esc(x.tip)}</p>
 <div class="bottom">${bookmark(x,'current')}<a class="btn primary" href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">阅读原文 ${icon('arrow')}</a></div>`)
}
function filterForm(){
 const pool=page==='saved'?Object.values(saved):report?.items||[]
 const options=(key,values)=>`<select name="${key}"><option value="">不限</option>${[...new Set(values)].map(v=>`<option ${filter[key]===v?'selected':''}>${esc(v)}</option>`).join('')}</select>`
 popup('筛选情报',`<form><label>信息来源${options('source',pool.map(x=>x.source))}</label><label>关注方向${options('tag',pool.flatMap(x=>x.tags))}</label><label><input name="unread" type="checkbox" ${filter.unread?'checked':''}> 仅看未读</label><div class="bottom"><button type="button" data-act="clear">重置</button><button class="btn primary">应用筛选</button></div></form>`)
 modal.querySelector('form').onsubmit=e=>{e.preventDefault();filter=Object.fromEntries(new FormData(e.target));modal.close();refresh()}
}
document.onclick=e=>{
 const b=e.target.closest('button,a')
 if(e.target===modal&&e.clientX!==0){
  const r=modal.getBoundingClientRect()
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)modal.close()
 }
 if(!b)return
 if(b.hash==='#home'&&location.hash==='#home'){route();return}
 const {act,cat,detail,save,name}=b.dataset
 if(name)modal.close()
 if(act==='add')addTopic()
 if(b.dataset.group!==undefined)compare(+b.dataset.group)
 if(b.dataset.match!==undefined)details(groupItems[+b.dataset.match])
 if(b.dataset.follow!==undefined){
  const g=groups[+b.dataset.follow]
  following=g.followed?following.filter(k=>k!==g.name):[g.name,...following]
  store('following',following)
  modal.close();refresh()
  notify((g.followed?'已取消聚焦 ':'Fox on ')+g.name)
 }
 if(cat){const jump=b.closest('.legend');if(jump)reset();tab=cat;refresh();if(jump)$('#feed').scrollIntoView({behavior:'smooth'})}
 if(detail!==undefined)details(available[+detail])
 if(save!==undefined){
  const x=save==='current'?current:available[+save]
  if(saved[x.url])delete saved[x.url];else saved[x.url]=x
  store('saved',saved)
  if(save==='current')b.outerHTML=bookmark(x,'current')
  else notify(saved[x.url]?'已加入我的收藏':'已取消收藏')
  draw()
 }
 if(act==='close')modal.close()
 if(act==='retry')route()
 if(act==='prev'||act==='next'){
  slide=(slide+(act==='prev'?-1:1)+leads.length)%leads.length
  $('.hero').outerHTML=hero()
 }
 if(act==='lead')details(leads[slide])
 if(act==='sources')popup('采集记录','<p>'+esc(report.date+' · '+report.mode)+'</p><p>各来源返回条数（时间筛选前）</p>'+report.sources.map(s=>'<div class="source">'+esc(s)+'</div>').join(''))
 if(act==='dates')popup('选择日报',archives())
 if(act==='filter')filterForm()
 if(act==='clear'){
  if(page==='saved'&&!Object.keys(saved).length)location.hash='home'
  modal.close();reset();refresh()
 }
}
modal.onclose=()=>{if(current){current=null;refresh()}}
query.oninput=()=>{tab='全部';refresh()}
document.onkeydown=e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&!modal.open){e.preventDefault();query.focus();query.select()}
}
route()

