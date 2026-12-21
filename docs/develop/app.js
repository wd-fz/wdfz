const $ = s => document.querySelector(s)
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const link = (name,path) => '<a target="_blank" rel="noopener" href="https://github.com/wd-fz/wdfz/'+esc(path)+'">'+esc(name)+' ↗</a>'
const colors = {'':'#9dc3ea','已完成':'#7bdfbd','待验证':'#f4c573','未完成':'#fb958b'}
const pill = s => '<b class="pill" style="--c:'+colors[s]+'">'+s+'</b>'
const fields = ['q','version','module','status']
const val = k => $('#'+k).value
const change = (k,v) => $('#'+k).value=v
const params = new URLSearchParams(location.search)
const issue = id => 'issues?q='+encodeURIComponent('is:issue '+id)
const block = (name,content) => '<div class="info"><strong>'+name+'</strong><p>'+content+'</p></div>'
async function init(){
 const response = await fetch('data.json',{cache:'no-cache'})
 if(!response.ok) throw Error(response.status)
 const {rows,sha,review} = await response.json()
 $('#base').innerHTML='审查基线　'+link('main · '+sha.slice(0,7),'commit/'+sha)+'　 /　 '+link('每日归档','tree/main/review/daily')
 const labels = {version:'全部版本',module:'全部模块',status:'全部状态'}
 for(const k in labels){
   const choices = [...new Set(rows.map(r=>r[k]))].sort()
   $('#'+k).innerHTML='<option value="">'+labels[k]+'</option>'+choices.map(s=>'<option>'+esc(s)+'</option>').join('')
 }
 for(const k of fields){
   change(k,params.get(k)||'')
   $('#'+k).oninput=render
 }
 $('#reset').onclick=()=>{fields.forEach(k=>change(k,''));render()}
 $('#stats').innerHTML=Object.keys(colors).map((s,i)=>{
   const n=rows.filter(r=>!s||r.status===s).length
   const percent=Math.round(n*100/rows.length)
   return '<button class="stat" data-state="'+s+'" style="--c:'+colors[s]+'"><i aria-hidden="true">'+['▦','✓','◷','○'][i]+'</i><div><span>'+(s||'全部事项')+'</span><b>'+n+'</b></div><em>'+(i?percent+'%':'')+'</em><u style="width:'+(i?percent:0)+'%"></u></button>'
 }).join('')
 $('#stats').onclick=e=>{
   const b=e.target.closest('button')
   if(b){change('status',b.dataset.state);render()}
 }
 function render(){
   const query = new URLSearchParams()
   fields.forEach(k=>{if(val(k)) query.set(k,val(k))})
   history.replaceState(null,'',location.pathname+(query.size?'?'+query:'')+location.hash)
   const matches=rows.filter(r=>fields.slice(1).every(k=>!val(k)||r[k]===val(k)) &&
    val('q').trim().toLowerCase().split(/\s+/).every(t=>[r.id,r.title,r.module,r.version,r.priority,r.status,r.original,r.criteria,r.reply,...Object.keys(r.links),...Object.values(r.links),...r.pr.map(p=>'#'+p)].join(' ').toLowerCase().includes(t)))
   document.querySelectorAll('.stat').forEach(b=>{
     const selected=b.dataset.state===val('status')
     b.classList.toggle('active',selected)
     b.setAttribute('aria-pressed',selected)
   })
   $('#count').textContent=matches.length+' / '+rows.length
   $('#rows').innerHTML=matches.map(r=>'<button class="grid" data-id="'+r.id+'"><code>'+r.id+'</code><strong>'+esc(r.title)+'</strong><span>'+esc(r.module)+'</span><span>'+esc(r.version)+'</span><div>'+pill(r.status)+'</div><span class="'+r.priority.toLowerCase()+'">'+r.priority+'</span><b class="arrow">›</b></button>').join('')||'<div class="info">没有匹配事项，请调整条件或点击重置。</div>'
 }
 $('#review').innerHTML='<div class="heading"><h2>开发动态 · 2026-12-20</h2>'+link('开放 PR','pulls')+'</div><div class="panel">'+
 block('已合并 · 冬季校园',link('#113','pull/113')+' 雪人、天气、抽屉与巡察调整已进入主线。'+link('提交 76c3931','commit/76c3931ff7fc0c7306c928d26a1fb2fd93d36312'))+
 block('已合并 · 抽屉字幕',link('#114','pull/114')+' 翻出物品时清除过期独白。')+
 block('审查中 · 独立于主线统计',link('#111 Android 单包','pull/111')+'　'+link('#100 角色与模型精修','pull/100'))+'</div>'+
 '<div class="heading"><h2>审查与整改</h2>'+link('历史答复','blob/main/'+review)+'</div><p>下列为全部事项的公开摘要。点开查看验收标准与证据。原表的“待完成”归入“未完成”。</p><div class="panel">'+rows.map(r=>'<button class="entry" data-id="'+r.id+'">'+pill(r.status)+'　<code>'+r.id+'</code>　<strong>'+esc(r.title)+'</strong><p>'+esc(r.reply)+'</p></button>').join('')+'</div>'
 document.addEventListener('click',e=>{
   if(e.target===$('dialog')) $('dialog').close()
   const id=e.target.closest('[data-id]')?.dataset.id
   if(!id)return
   const r=rows.find(x=>x.id===id)
   const links={...r.links}
   r.pr.forEach(n=>links['PR #'+n]='pull/'+n)
   links['计划目录']='tree/main/docs/plan'
   links['按编号查 Issue']=issue(id)
   links['审查原文']='blob/'+sha+'/'+review+'#L'+r.line
   $('article').innerHTML='<code>'+id+' · '+r.priority+'</code>　'+pill(r.status)+'<h2 id="title">'+esc(r.title)+'</h2><p>'+esc(r.module+'　/　'+r.version+'　/　原表 '+r.original)+'</p><h3>整改答复</h3><p>'+esc(r.reply)+'</p><h3>验收标准</h3><p>'+esc(r.criteria)+'</p><h3>证据与索引</h3><div class="links">'+Object.entries(links).map(([k,v])=>link(k,v)).join('')+'</div>'
   $('dialog').showModal()
 })
 $('#release').innerHTML='<div class="heading"><h2>版本与快照</h2>'+link('全部发布','releases')+'</div><div class="panel" id="versions">'+
 block('正式版 · 已有发布记录',link('v0.8.3','releases/tag/v0.8.3'))+
 block('快照 · 已有发布记录',link('v0.8.3-snapshot-76c3931ff7fc','releases/tag/v0.8.3-snapshot-76c3931ff7fc'))+
 block('归档依据',link('2026-12-20 日报','blob/main/review/daily/2026-12-20.md')+'。关联版本用于追踪验收范围，不表示该版本已包含所有改动。')+'</div><p id="sync">正在核对 GitHub 公开发行列表…</p>'+
 '<div class="heading"><h2>CI 检查范围</h2>'+link('Actions 记录','actions')+'</div><div class="panel">'+
 block('正式版 · 全量','同一 main 提交执行五组 Godot 回归、结构与工具、联机规则和重连、三组窗口、四人 30 分钟压力、X11 / Wayland、四平台构建及附件校验。')+
 block('快照版 · 缩减','结构与工具、完整无窗口回归、基础联机与双人 ENet、Android 网络和远程单测、四平台构建和附件。省略双渲染窗口、四人弱网长测及重复桌面导出。')+
 block('调试版 · 编译','Android ARM64 导出、调试签名及产物完整性校验。')+
 block('代码 PR','草稿跳过，准备就绪后默认快照级。ci-full 扩展全量矩阵，lan-soak 增加压力测试。')+
 block('纯文档与审查截图','路径过滤免游戏 CI。混合工作流、代码或资源变更按适用范围检查。自动化通过不代表真机验收。'+link('检查规范','blob/main/docs/项目结构与持续集成.md#github-actions'))+'</div>'
 let requested=false
 function tab(){
   const current=['#release','#review'].includes(location.hash)?location.hash:'#board'
   for(const a of document.querySelectorAll('nav a')){
     $(a.hash).hidden=a.hash!==current
     a.classList.toggle('on',a.hash===current)
   }
   if(current==='#release'&&!requested){requested=true;releases()}
 }
 window.onhashchange=tab
 document.querySelectorAll('nav a').forEach(a=>a.onclick=e=>{
   e.preventDefault();history.pushState(null,'',a.hash);tab();window.scrollTo(0,0)
 })
 render();tab()
}
async function releases(){
 try{
  const res=await fetch('https://api.github.com/repos/wd-fz/wdfz/releases?per_page=50',{signal:AbortSignal.timeout(8000)})
  if(!res.ok) throw Error()
  const items=(await res.json()).filter(x=>!x.draft&&/^v[0-9.]+(-snapshot-[a-f0-9]+)?$/i.test(x.tag_name)).sort((a,b)=>Date.parse(b.published_at)-Date.parse(a.published_at))
  const versions=[items.find(x=>!x.prerelease&&!x.tag_name.includes('-')),items.find(x=>x.tag_name.includes('-snapshot-'))]
  if(!versions.every(Boolean))throw Error()
  $('#versions').innerHTML=versions.map((x,i)=>block((i?'快照':'正式版')+' · 已发布',link(x.tag_name,'releases/tag/'+encodeURIComponent(x.tag_name))+'　'+new Date(x.published_at).toLocaleDateString('zh-CN'))).join('')
  $('#sync').textContent='根据 GitHub 最近 50 条公开发行记录更新。'
 }catch{$('#sync').textContent='未能核实两类最新发布，显示历史记录。请查阅全部发布。'}
}
init().catch(e=>{$('#base').textContent='审查数据载入失败，请刷新重试。';console.error(e)})
