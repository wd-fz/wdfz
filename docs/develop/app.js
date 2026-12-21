'use strict'
const $ = (s, el = document) => el.querySelector(s)
const $$ = (s, el = document) => [...el.querySelectorAll(s)]
const esc = s => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;')
const link = (name, path) => '<a target="_blank" rel="noopener" href="https://github.com/wd-fz/wdfz/' + esc(path) + '">' + esc(name) + '<span class="ext" aria-hidden="true">↗</span></a>'
const svg = d => '<svg class="ico" viewBox="0 0 16 16" aria-hidden="true">' + d + '</svg>'
const icon = {
  ok: svg('<path d="M3.6 8.4l2.9 2.9 5.9-6.6"/>'),
  wait: svg('<circle cx="8" cy="8" r="5.8"/><path d="M8 4.9v3.3l2.1 1.3"/>'),
  open: svg('<circle cx="8" cy="8" r="5.8"/><path d="M8 5v3.6M8 11v.01"/>'),
  all: svg('<rect x="2.4" y="2.4" width="11.2" height="11.2" rx="2.6"/><path d="M5.4 6h5.2M5.4 8.4h5.2M5.4 10.8h3"/>'),
  merge: svg('<circle cx="4.5" cy="3.4" r="1.6"/><circle cx="4.5" cy="12.6" r="1.6"/><circle cx="11.5" cy="8" r="1.6"/><path d="M4.5 5v6M4.5 5.4c0 2.4 2.2 2.6 5.4 2.6"/>'),
  pr: svg('<circle cx="4.5" cy="3.4" r="1.6"/><circle cx="4.5" cy="12.6" r="1.6"/><circle cx="11.5" cy="12.6" r="1.6"/><path d="M4.5 5v6M11.5 11V6.6a2 2 0 0 0-2-2H7.4M8.8 3.2 7.3 4.6 8.8 6"/>'),
  commit: svg('<circle cx="8" cy="8" r="2.6"/><path d="M1.6 8h3.8M10.6 8h3.8"/>'),
  calendar: svg('<rect x="2.4" y="3.2" width="11.2" height="10.4" rx="2"/><path d="M2.4 6.6h11.2M5.4 1.8v2.6M10.6 1.8v2.6"/>'),
  tag: svg('<path d="M2.4 8.4V2.4h6l5.2 5.2-6 6z"/><circle cx="5.5" cy="5.5" r="1"/>'),
  chev: svg('<path d="M6 3.5 10.5 8 6 12.5"/>'),
  search: svg('<circle cx="7" cy="7" r="4.6"/><path d="m10.4 10.4 3.6 3.6"/>'),
  close: svg('<path d="m4 4 8 8m0-8-8 8"/>')
}
// 状态名与配色键；“全部”只用于统计卡
const STATES = [['已完成', 'ok'], ['待验证', 'wait'], ['未完成', 'open']]
const KEY = Object.fromEntries(STATES)
const pill = s => '<b class="pill s-' + KEY[s] + '">' + icon[KEY[s]] + esc(s) + '</b>'
const prio = p => '<span class="prio ' + esc(p.toLowerCase()) + '">' + esc(p) + '</span>'
const fields = ['q', 'version', 'module', 'status', 'priority']
const val = k => $('#' + k).value
const change = (k, v) => { $('#' + k).value = v }
const params = new URLSearchParams(location.search)
const issue = id => 'issues?q=' + encodeURIComponent('is:issue ' + id)
const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches
const motion = () => reduced() ? 'auto' : 'smooth'
const hover = matchMedia('(hover: hover) and (pointer: fine)')
// 数字滚动到最终值；减少动态效果或标签页在后台时直接显示结果
function countUp(el, to, delay = 0) {
  if (reduced() || !to) { el.textContent = to; return }
  el.textContent = 0
  el.dataset.counting = ''
  const start = performance.now() + delay
  const tick = now => {
    const t = Math.min(1, Math.max(0, (now - start) / 900))
    el.textContent = Math.round(to * (1 - (1 - t) ** 3))
    if (t < 1) requestAnimationFrame(tick)
    else delete el.dataset.counting
  }
  requestAnimationFrame(tick)
}
// 关联版本：正式版本号从新到旧，其余（如“跨版本”）排在最后
const byVersion = (a, b) => {
  const x = /^v([\d.]+)$/.exec(a), y = /^v([\d.]+)$/.exec(b)
  if (!x || !y) return x ? -1 : y ? 1 : a.localeCompare(b, 'zh-CN')
  const p = x[1].split('.').map(Number), q = y[1].split('.').map(Number)
  for (let i = 0; i < Math.max(p.length, q.length); i++) if ((q[i] || 0) !== (p[i] || 0)) return (q[i] || 0) - (p[i] || 0)
  return 0
}
const ORDER = {
  version: byVersion,
  module: (a, b) => a.localeCompare(b, 'zh-CN'),
  status: (a, b) => STATES.findIndex(s => s[0] === a) - STATES.findIndex(s => s[0] === b),
  priority: (a, b) => a.localeCompare(b)
}
const NEWS = {
  date: '2026-12-20',
  items: [
    { kind: 'pr', state: '审查中', title: '独立于主线统计', body: link('#111 Android 单包', 'pull/111') + '　' + link('#100 角色与模型精修', 'pull/100') },
    { kind: 'merge', state: '已合并', title: '抽屉字幕', body: link('#114', 'pull/114') + ' 翻出物品时清除过期独白。' },
    { kind: 'merge', state: '已合并', title: '冬季校园', body: link('#113', 'pull/113') + ' 雪人、天气、抽屉与巡察调整已进入主线。' + link('提交 76c3931', 'commit/76c3931ff7fc0c7306c928d26a1fb2fd93d36312') }
  ]
}
// 公开 API 不可用时展示的已核实发行记录
const KNOWN = [
  { tag_name: 'v0.8.3', published_at: '2026-12-15T19:05:53Z' },
  { tag_name: 'v0.8.3-snapshot-76c3931ff7fc', published_at: '2026-12-20T12:16:29Z' }
]
const CI = [
  ['发布构建', [
    ['正式版', '全量', '同一 main 提交执行五组 Godot 回归、结构与工具、联机规则和重连、三组窗口、四人 30 分钟压力、X11 / Wayland、四平台构建及附件校验。'],
    ['快照版', '缩减', '结构与工具、完整无窗口回归、基础联机与双人 ENet、Android 网络和远程单测、四平台构建和附件。省略双渲染窗口、四人弱网长测及重复桌面导出。'],
    ['调试版', '编译', 'Android ARM64 导出、调试签名及产物完整性校验。']
  ]],
  ['PR 检查', [
    ['代码 PR', '默认快照级', '草稿跳过，准备就绪后默认快照级。ci-full 扩展全量矩阵，lan-soak 增加压力测试。'],
    ['纯文档与审查截图', '免游戏 CI', '路径过滤免游戏 CI。混合工作流、代码或资源变更按适用范围检查。自动化通过不代表真机验收。' + link('检查规范', 'blob/main/docs/项目结构与持续集成.md#github-actions')]
  ]]
]

async function init() {
  const response = await fetch('data.json', { cache: 'no-cache' })
  if (!response.ok) throw Error(response.status)
  const { rows, sha, review } = await response.json()
  const total = rows.length
  const pct = n => Math.round(n * 100 / total)
  const count = (list, s) => list.filter(r => r.status === s).length
  const counts = STATES.map(([s]) => count(rows, s))

  $('#base').innerHTML = '<a class="chip" target="_blank" rel="noopener" href="https://github.com/wd-fz/wdfz/commit/' + esc(sha) + '">' + icon.commit + '审查基线 <b>main · ' + esc(sha.slice(0, 7)) + '</b><span class="ext" aria-hidden="true">↗</span></a>' +
    '<a class="chip" target="_blank" rel="noopener" href="https://github.com/wd-fz/wdfz/tree/main/review/daily">' + icon.calendar + '每日归档<span class="ext" aria-hidden="true">↗</span></a>'
  $('#source').innerHTML = '数据来自 ' + link('审查主表', 'blob/' + sha + '/' + review) + ' · ' + link('main · ' + sha.slice(0, 7), 'commit/' + sha) + ' · 共 ' + total + ' 项'

  // 整体进度：一条细分段条，数字由下方统计卡给出
  const legend = STATES.map(([s, k]) => '<span><i class="sw s-' + k + '"></i>' + s + '</span>').join('')
  $('#progress').innerHTML = '<div class="progress-head"><span>整体进度</span><span><b>' + counts[0] + '</b>/ ' + total + ' 已完成</span></div>' +
    '<div class="segbar" role="img" aria-label="整体进度：' + STATES.map(([s], i) => s + ' ' + counts[i] + ' 项（' + pct(counts[i]) + '%）').join('，') + '，共 ' + total + ' 项">' +
    STATES.map(([s, k], i) => counts[i] ? '<i class="seg s-' + k + '" data-seg="' + s + '" style="flex-grow:' + counts[i] + '"></i>' : '').join('') + '</div>' +
    '<div class="legend">' + legend + '</div>'
  $('#legend').innerHTML = legend

  $('#stats').innerHTML = [['', 'all', '全部事项'], ...STATES.map(([s, k]) => [s, k, s])].map(([s, k, label], i) => {
    const n = s ? count(rows, s) : total
    return '<button class="stat spot s-' + k + '" type="button" data-state="' + s + '" aria-pressed="false" aria-label="' + label + ' ' + n + ' 项' + (s ? '，占 ' + pct(n) + '%' : '') + '" style="--i:' + i + '"><span class="stat-icon">' + icon[k] + '</span><span class="stat-label">' + label + '</span><span class="stat-value"><b>' + n + '</b><em>' + (s ? pct(n) + '%' : '项') + '</em></span></button>'
  }).join('')
  $$('.stat-value b').forEach((b, i) => countUp(b, +b.textContent, 180 + i * 70))
  countUp($('.progress-head b'), counts[0], 420)
  $('#board').removeAttribute('aria-busy')

  // 分布：同一张卡片内共用比例尺，柱长为事项数，分段为状态
  const groups = (key, sort) => [...new Set(rows.map(r => r[key]))].map(v => {
    const list = rows.filter(r => r[key] === v)
    return { key, v, n: list.length, c: STATES.map(([s]) => count(list, s)) }
  }).sort(sort)
  const bars = (list, max) => '<div class="bars">' + list.map((g, i) => '<button class="bar-row" type="button" style="--i:' + i + '" data-key="' + g.key + '" data-value="' + esc(g.v) + '" aria-pressed="false" aria-label="' + esc(g.v) + '：共 ' + g.n + ' 项，' + STATES.map(([s], i) => s + ' ' + g.c[i]).join('，') + '。筛选事项">' +
    '<span class="bar-name">' + esc(g.v) + '</span><span class="bar-track"><span class="bar-fill" style="width:' + (g.n * 100 / max).toFixed(2) + '%">' +
    STATES.map(([, k], i) => g.c[i] ? '<i class="seg s-' + k + '" style="flex-grow:' + g.c[i] + '"></i>' : '').join('') + '</span></span><span class="bar-num">' + g.n + '</span></button>').join('') + '</div>'
  const head = (title, note) => '<header class="card-head"><h3>' + title + '</h3><span>' + note + '</span></header>'
  const modules = groups('module', (a, b) => b.n - a.n || ORDER.module(a.v, b.v))
  const levels = groups('priority', (a, b) => ORDER.priority(a.v, b.v))
  const versions = groups('version', (a, b) => byVersion(a.v, b.v))
  const side = Math.max(...levels.map(g => g.n), ...versions.map(g => g.n))
  $('#by-module').innerHTML = head('按模块', modules.length + ' 个模块') + bars(modules, Math.max(...modules.map(g => g.n)))
  $('#by-other').innerHTML = head('按优先级', 'P0 最高') + bars(levels, side) + head('按关联版本', '关联验收批次') + bars(versions, side)
  const lookup = new Map([...modules, ...levels, ...versions].map(g => [g.key + '|' + g.v, g]))
  // 分布条进入视口时从基线展开
  const reveal = new IntersectionObserver(list => list.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); reveal.unobserve(e.target) }
  }), { threshold: 0.2 })
  for (const c of $$('.dist .card')) reduced() ? c.classList.add('in') : reveal.observe(c)

  const labels = { version: '全部版本', module: '全部模块', status: '全部状态', priority: '全部优先级' }
  for (const k in labels) {
    const choices = [...new Set(rows.map(r => r[k]))].sort(ORDER[k])
    $('#' + k).innerHTML = '<option value="">' + labels[k] + '</option>' + choices.map(s => '<option>' + esc(s) + '</option>').join('')
  }
  for (const k of fields) {
    change(k, params.get(k) || '')
    $('#' + k).oninput = render
  }
  const reset = () => { fields.forEach(k => change(k, '')); render() }
  $('#reset').onclick = reset
  const toList = () => {
    const top = $('#list').getBoundingClientRect().top
    if (top < 60 || top > innerHeight * 0.55) $('#list').scrollIntoView({ behavior: motion(), block: 'start' })
  }
  $('#stats').onclick = e => {
    const b = e.target.closest('.stat')
    if (b) { change('status', b.dataset.state); render(); toList() }
  }
  $('#board').addEventListener('click', e => {
    const b = e.target.closest('.bar-row')
    if (!b) return
    change(b.dataset.key, val(b.dataset.key) === b.dataset.value ? '' : b.dataset.value)
    hideTip(); render(); toList()
  })

  const haystack = r => [r.id, r.title, r.module, r.version, r.priority, r.status, r.original, r.criteria, r.reply, ...Object.keys(r.links), ...Object.values(r.links), ...r.pr.map(p => '#' + p)].join(' ').toLowerCase()
  const row = (r, i) => '<button class="grid row s-' + KEY[r.status] + '" type="button" style="--i:' + Math.min(i, 14) + '" data-id="' + esc(r.id) + '"><code>' + esc(r.id) + '</code><strong>' + esc(r.title) + '</strong><span class="tag">' + esc(r.module) + '</span><span class="ver">' + esc(r.version) + '</span><span class="st">' + pill(r.status) + '</span>' + prio(r.priority) + '<span class="arrow" aria-hidden="true">' + icon.chev + '</span></button>'
  let first = true
  function render() {
    const query = new URLSearchParams()
    fields.forEach(k => { if (val(k)) query.set(k, val(k)) })
    const search = query.toString()
    history.replaceState(null, '', location.pathname + (search ? '?' + search : '') + location.hash)
    const terms = val('q').trim().toLowerCase().split(/\s+/).filter(Boolean)
    const matches = rows.filter(r => fields.slice(1).every(k => !val(k) || r[k] === val(k)) && terms.every(t => haystack(r).includes(t)))
    $$('.stat').forEach(b => {
      const on = b.dataset.state === val('status')
      b.classList.toggle('active', on)
      b.setAttribute('aria-pressed', on)
    })
    $$('.bar-row').forEach(b => {
      const on = val(b.dataset.key) === b.dataset.value
      b.classList.toggle('active', on)
      b.setAttribute('aria-pressed', on)
    })
    $$('.filters select').forEach(s => s.classList.toggle('set', !!s.value))
    $('#reset').disabled = !fields.some(val)
    $('#count').textContent = matches.length + ' / ' + total
    $('#rows').classList.toggle('first', first)
    first = false
    $('#rows').innerHTML = matches.map(row).join('') || '<div class="empty">' + icon.search + '<strong>没有匹配事项</strong><span>请调整条件或点击重置。</span><button type="button" data-reset>重置筛选</button></div>'
  }
  $('#rows').addEventListener('click', e => { if (e.target.closest('[data-reset]')) { reset(); $('#q').focus() } })

  // 悬停提示：按状态列出数量，数字也可从筛选后的列表和无障碍名称读到
  const tipFor = el => {
    if (el.dataset.seg) {
      const i = STATES.findIndex(s => s[0] === el.dataset.seg)
      return '<strong>' + esc(el.dataset.seg) + '</strong><span class="tip-row"><i class="s-' + STATES[i][1] + '"></i><b>' + counts[i] + '</b>项 · ' + pct(counts[i]) + '%</span>'
    }
    const g = lookup.get(el.dataset.key + '|' + el.dataset.value)
    return '<strong>' + esc(g.v) + '</strong>' + STATES.map(([s, k], i) => '<span class="tip-row"><i class="s-' + k + '"></i><b>' + g.c[i] + '</b>' + s + '</span>').join('') + '<small>共 ' + g.n + ' 项 · 点击筛选</small>'
  }
  const tip = $('#tip')
  function showTip(el) {
    tip.innerHTML = tipFor(el)
    const shown = tip.classList.contains('show')
    if (!shown) tip.style.transition = 'none'
    const anchor = (el.querySelector('.bar-fill') || el).getBoundingClientRect()
    const box = tip.getBoundingClientRect()
    const x = Math.min(Math.max(8, anchor.right - box.width / 2), innerWidth - box.width - 8)
    const y = anchor.top - box.height - 12
    const floor = Math.max(8, $('.top').getBoundingClientRect().bottom + 8)
    tip.style.left = x + 'px'
    tip.style.top = (y < floor ? anchor.bottom + 12 : y) + 'px'
    if (!shown) { tip.getBoundingClientRect(); tip.style.transition = '' }
    tip.classList.add('show')
  }
  function hideTip() { tip.classList.remove('show') }
  document.addEventListener('pointerover', e => {
    const el = e.pointerType !== 'touch' && e.target.closest('.bar-row,[data-seg]')
    el ? showTip(el) : hideTip()
  })
  document.addEventListener('focusin', e => { const el = e.target.closest('.bar-row'); el ? showTip(el) : hideTip() })
  document.addEventListener('focusout', hideTip)

  // 审查与整改
  const card = r => '<button class="entry spot s-' + KEY[r.status] + '" type="button" data-id="' + esc(r.id) + '"><span class="entry-top"><code>' + esc(r.id) + '</code>' + prio(r.priority) + '<span class="entry-meta">' + esc(r.module) + ' · ' + esc(r.version) + '</span></span><strong>' + esc(r.title) + '</strong><p>' + esc(r.reply) + '</p></button>'
  $('#review').innerHTML = '<div class="section-head"><h2>开发动态 <small>' + NEWS.date + '</small></h2>' + link('开放 PR', 'pulls') + '</div><ol class="timeline">' +
    NEWS.items.map(n => '<li class="tl ' + (n.kind === 'merge' ? 's-ok' : 's-all') + '"><span class="dot">' + icon[n.kind] + '</span><div class="tl-body"><p class="tl-title"><b class="badge">' + n.state + '</b>' + n.title + '</p><p>' + n.body + '</p></div></li>').join('') + '</ol>' +
    '<div class="section-head"><h2>审查与整改 <small>' + total + ' 项</small></h2>' + link('历史答复', 'blob/main/' + review) + '</div><p class="intro">下列为全部事项的公开摘要，按状态分组。点开查看验收标准与证据。原表的“待完成”归入“未完成”。</p>' +
    [...STATES].reverse().map(([s, k]) => {
      const list = rows.filter(r => r.status === s)
      return list.length ? '<div class="group s-' + k + '"><h3 class="group-head">' + icon[k] + s + '<span>' + list.length + '</span></h3><div class="cards">' + list.map(card).join('') + '</div></div>' : ''
    }).join('')

  // 详情
  const dialog = $('dialog')
  let opener = null
  document.addEventListener('click', e => {
    if (e.target === dialog) return dialog.close()
    const trigger = e.target.closest('[data-id]')
    if (!trigger) return
    const r = rows.find(x => x.id === trigger.dataset.id)
    const links = { ...r.links }
    r.pr.forEach(n => { links['PR #' + n] = 'pull/' + n })
    links['计划目录'] = 'tree/main/docs/plan'
    links['按编号查 Issue'] = issue(r.id)
    links['审查原文'] = 'blob/' + sha + '/' + review + '#L' + r.line
    const meta = [['模块', r.module], ['关联版本', r.version], ['原表状态', r.original], ['优先级', r.priority]]
    dialog.innerHTML = '<div class="dlg s-' + KEY[r.status] + '"><div class="dlg-head"><code>' + esc(r.id) + '</code>' + prio(r.priority) + pill(r.status) + '<form method="dialog"><button class="close" aria-label="关闭">' + icon.close + '</button></form></div>' +
      '<h2 id="title">' + esc(r.title) + '</h2><dl class="meta">' + meta.map(([k, v]) => '<div><dt>' + k + '</dt><dd>' + esc(v) + '</dd></div>').join('') + '</dl>' +
      '<section><h3>整改答复</h3><p>' + esc(r.reply) + '</p></section><section><h3>验收标准</h3><p>' + esc(r.criteria) + '</p></section>' +
      '<section><h3>证据与索引</h3><div class="links">' + Object.entries(links).map(([k, v]) => link(k, v)).join('') + '</div></section></div>'
    opener = trigger
    hideTip()
    dialog.showModal()
    dialog.scrollTop = 0
  })
  dialog.addEventListener('close', () => { if (opener && opener.isConnected) opener.focus(); opener = null })

  // 版本与 CI
  $('#release').innerHTML = '<div class="section-head"><h2>版本与快照</h2>' + link('全部发布', 'releases') + '</div><div class="vers" id="versions">' + versionCards(KNOWN, false) + '</div>' +
    '<p class="sync" id="sync">正在核对 GitHub 公开发行列表…</p><p class="note">归档依据：' + link('2026-12-20 日报', 'blob/main/review/daily/2026-12-20.md') + '。关联版本用于追踪验收范围，不表示该版本已包含所有改动。</p>' +
    '<div class="section-head"><h2>CI 检查范围</h2>' + link('Actions 记录', 'actions') + '</div>' +
    CI.map(([group, list]) => '<h3 class="sub">' + group + '</h3><div class="ci' + (list.length === 2 ? ' two' : '') + '">' +
      list.map(([name, tier, text]) => '<article class="ci-card spot"><header><h4>' + name + '</h4><span class="tier">' + tier + '</span></header><p>' + text + '</p></article>').join('') + '</div>').join('')

  // 分区指示条随当前分区滑动；尺寸变化时直接对齐
  const ind = $('.top nav .ind')
  function placeInd(animate) {
    const a = $('.top nav a.on')
    if (!a) return
    if (!animate) ind.style.transition = 'none'
    ind.style.setProperty('--x', a.offsetLeft + 'px')
    ind.style.setProperty('--w', a.offsetWidth + 'px')
    if (!animate) { ind.getBoundingClientRect(); ind.style.transition = '' }
    ind.classList.add('ready')
  }
  new ResizeObserver(() => placeInd(false)).observe($('.top nav'))
  if (document.fonts) document.fonts.ready.then(() => placeInd(false))

  let requested = false
  function tab() {
    const current = ['#release', '#review'].includes(location.hash) ? location.hash : '#board'
    for (const a of $$('.top nav a')) {
      const on = a.hash === current
      $(a.hash).hidden = !on
      a.classList.toggle('on', on)
      on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')
    }
    placeInd(ind.classList.contains('ready'))
    hideTip()
    if (current === '#release' && !requested) { requested = true; releases() }
  }
  window.onhashchange = tab
  window.onpopstate = tab
  $$('.top nav a').forEach(a => {
    a.onclick = e => {
      e.preventDefault()
      if (a.hash !== location.hash) history.pushState(null, '', a.hash)
      tab()
      window.scrollTo(0, 0)
    }
  })
  render()
  tab()
}

function versionCards(list, live) {
  return list.map((x, i) => '<article class="ver-card spot ' + (i ? 's-all' : 's-mint') + '"><span class="ver-kind">' + icon.tag + (i ? '快照' : '正式版') + ' · ' + (live ? '已发布' : '已有发布记录') + '</span>' +
    '<a class="ver-tag" target="_blank" rel="noopener" href="https://github.com/wd-fz/wdfz/releases/tag/' + encodeURIComponent(x.tag_name) + '">' + esc(x.tag_name) + '<span class="ext" aria-hidden="true">↗</span></a>' +
    '<time datetime="' + esc(x.published_at) + '">' + new Date(x.published_at).toLocaleDateString('zh-CN', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Shanghai' }) + ' 发布</time></article>').join('')
}

async function releases() {
  const sync = $('#sync')
  try {
    const res = await fetch('https://api.github.com/repos/wd-fz/wdfz/releases?per_page=50', AbortSignal.timeout ? { signal: AbortSignal.timeout(8000) } : {})
    if (!res.ok) throw Error(res.status)
    const items = (await res.json()).filter(x => !x.draft && /^v[0-9.]+(-snapshot-[a-f0-9]+)?$/i.test(x.tag_name)).sort((a, b) => Date.parse(b.published_at) - Date.parse(a.published_at))
    const versions = [items.find(x => !x.prerelease && !x.tag_name.includes('-')), items.find(x => x.tag_name.includes('-snapshot-'))]
    if (!versions.every(Boolean)) throw Error('missing')
    $('#versions').innerHTML = versionCards(versions, true)
    sync.textContent = '根据 GitHub 最近 50 条公开发行记录更新。'
    sync.className = 'sync ok'
  } catch {
    sync.textContent = '未能核实两类最新发布，显示历史记录。请查阅全部发布。'
    sync.className = 'sync off'
  }
}

// 顶栏阴影与回到顶部
const header = $('.top'), totop = $('.totop')
let ticking = false
addEventListener('scroll', () => {
  $('#tip').classList.remove('show')
  if (ticking) return
  ticking = true
  requestAnimationFrame(() => {
    ticking = false
    header.classList.toggle('scrolled', scrollY > 4)
    totop.classList.toggle('show', scrollY > innerHeight * 1.2)
  })
}, { passive: true })
totop.onclick = () => {
  scrollTo({ top: 0, behavior: motion() })
  $('#main').focus({ preventScroll: true })
}

// 精细指针：头图轻微视差、卡片跟随光斑
const hero = $('.hero')
hero.addEventListener('pointermove', e => {
  if (!hover.matches || reduced()) return
  const b = hero.getBoundingClientRect()
  hero.style.setProperty('--px', ((e.clientX - b.left) / b.width - 0.5) * -14 + 'px')
  hero.style.setProperty('--py', ((e.clientY - b.top) / b.height - 0.5) * -10 + 'px')
})
hero.addEventListener('pointerleave', () => { hero.style.removeProperty('--px'); hero.style.removeProperty('--py') })
document.addEventListener('pointermove', e => {
  const el = hover.matches && e.target.closest && e.target.closest('.spot')
  if (!el) return
  const b = el.getBoundingClientRect()
  el.style.setProperty('--mx', e.clientX - b.left + 'px')
  el.style.setProperty('--my', e.clientY - b.top + 'px')
}, { passive: true })

init().catch(e => {
  $('#base').innerHTML = '<span class="chip error">审查数据载入失败，请刷新重试。</span>'
  for (const id of ['#stats', '#by-module', '#by-other']) $(id).replaceChildren()
  $('#rows').innerHTML = '<div class="empty">' + icon.open + '<strong>审查数据载入失败</strong><span>请检查网络后重新载入。</span><button type="button" onclick="location.reload()">重新载入</button></div>'
  console.error(e)
})
