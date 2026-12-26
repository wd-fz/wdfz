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
  prev: svg('<path d="M10 3.5 5.5 8 10 12.5"/>'),
  link: svg('<path d="M6.9 9.1a2.6 2.6 0 0 0 3.7 0l2.1-2.1A2.6 2.6 0 0 0 9 3.3l-.8.8"/><path d="M9.1 6.9a2.6 2.6 0 0 0-3.7 0L3.3 9A2.6 2.6 0 0 0 7 12.7l.8-.8"/>'),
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
const EASE = 'cubic-bezier(.2,.8,.2,1)'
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
// 弹窗关闭：先播放离场动画再关闭；减少动态效果时直接关闭
function dismiss(d) {
  if (!d.open || d.classList.contains('closing')) return
  if (reduced()) return d.close()
  d.classList.add('closing')
  const done = () => { if (d.classList.contains('closing')) d.close() }
  Promise.race([Promise.all(d.getAnimations().map(a => a.finished)), new Promise(r => setTimeout(r, 500))]).then(done, done)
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
// 排序：列头首次点击的方向（1 升序，-1 降序）；网址中降序写作 -key，默认按编号升序
const FIRST = { id: 1, module: 1, version: -1, status: 1, priority: 1 }
const PROGRESS = ['未完成', '待验证', '已完成']
const semver = v => { const m = /^v([\d.]+)$/.exec(v); return m && m[1].split('.').map(Number) }
const CMP = {
  id: (a, b) => a.id.localeCompare(b.id, 'en', { numeric: true }),
  module: (a, b) => a.module.localeCompare(b.module, 'zh-CN'),
  version: (a, b) => {
    const p = semver(a.version), q = semver(b.version)
    if (!p || !q) return a.version.localeCompare(b.version, 'zh-CN')
    for (let i = 0; i < Math.max(p.length, q.length); i++) if ((p[i] || 0) !== (q[i] || 0)) return (p[i] || 0) - (q[i] || 0)
    return 0
  },
  status: (a, b) => PROGRESS.indexOf(a.status) - PROGRESS.indexOf(b.status),
  priority: (a, b) => a.priority.localeCompare(b.priority)
}
const SORT_LABELS = { id: '按编号排序', '-id': '按编号倒序', priority: '优先级从高到低', '-priority': '优先级从低到高', status: '未完成在前', '-status': '已完成在前', '-version': '新版本在前', version: '旧版本在前', module: '按模块名称', '-module': '按模块名称倒序' }
const parseSort = v => {
  const key = String(v || '').replace(/^-/, '')
  return Object.prototype.hasOwnProperty.call(CMP, key) ? { key, dir: String(v).startsWith('-') ? -1 : 1 } : { key: 'id', dir: 1 }
}
const sortValue = s => (s.dir < 0 ? '-' : '') + s.key
// “跨版本”等非版本号在两种方向下都排在最后；同值按编号
const sorted = (list, { key, dir }) => {
  const tail = r => key === 'version' && !semver(r.version) ? 1 : 0
  return [...list].sort((a, b) => tail(a) - tail(b) || dir * CMP[key](a, b) || CMP.id(a, b))
}
// 搜索词高亮：不区分大小写地包上 <mark>，其余文字照常转义
function hl(text, ts) {
  text = String(text)
  const lower = text.toLowerCase()
  if (!ts.length || lower.length !== text.length) return esc(text)
  const marks = []
  for (const t of ts) for (let i = lower.indexOf(t); i !== -1; i = lower.indexOf(t, i + t.length)) marks.push([i, i + t.length])
  marks.sort((a, b) => a[0] - b[0])
  let out = '', pos = 0
  for (const [s, e] of marks) {
    if (e <= pos) continue
    const from = Math.max(s, pos)
    out += esc(text.slice(pos, from)) + '<mark>' + esc(text.slice(from, e)) + '</mark>'
    pos = e
  }
  return out + esc(text.slice(pos))
}
// 命中摘要：搜索词只出现在答复、验收标准或证据里时，在标题下显示命中的上下文
function snippet(r, ts) {
  const shown = [r.id, r.title, r.module, r.version].join(' ').toLowerCase()
  const t = ts.find(x => !shown.includes(x))
  if (!t) return ''
  for (const text of [r.reply, r.criteria, ...Object.keys(r.links), ...Object.values(r.links)]) {
    const s = String(text), i = s.toLowerCase().indexOf(t)
    if (i < 0) continue
    const from = Math.max(0, i - 14), to = Math.min(s.length, i + t.length + 26)
    return '<small class="snip">' + (from ? '…' : '') + hl(s.slice(from, to), ts) + (to < s.length ? '…' : '') + '</small>'
  }
  return ''
}
const NEWS = {
  date: '2026-12-26',
  items: [
    { kind: 'pr', state: '待试听', title: '驾驶与死亡演出声音', body: link('#132', 'pull/132') + ' 压低引擎，让追赶脚步更容易分辨。雨中死亡保留雨声，电梯短版补回主题声。考试和观战随现场切换，放学长铃在客机同步起停。' + link('四组前后录音', 'blob/main/pictures/声音重做/场景衔接/README.md') + '　' + link('逐项复核', 'blob/main/review/2026-12-26.md') },
    { kind: 'pr', state: '待试听', title: '全部音效重做', body: link('#124', 'pull/124') + ' 重做 216 种音效和 27 条环境循环。校园更安静，怪声有固定的方位和远近，隔着墙会变闷。走廊、楼梯间和车库各有自己的回响，手电、柜子和纸张等动作补上了声音。' + link('新旧录音对照图', 'blob/786d2a7d52a468ff1d79b8849275f07f846cb2ee/pictures/声音重做/README.md') + '　' + link('#129', 'pull/129') + ' 让声音提前读好，消除转头时的轻微爆点，并修好网页版没有声音，网页版已重新部署。尚无真人试听。' },
    { kind: 'pr', state: '待实机', title: '穿过传送门与档案精修', body: link('精修 #127', 'pull/127') + '　' + link('原帧对照', 'blob/265d66397200ad6cee46c7f06a903ffcbf8d78b1/pictures/档案精修/README.md') + '　复拍实验室三种状态和完整穿越，出口随镜头前进逐渐打开。现场、独立布景与九档结算附同进度对照。真机表现待验。' },
    { kind: 'pr', state: '待实机', title: '首次进楼与档案重播', body: link('#128', 'pull/128') + ' 入校时按余量预绘行政楼、车库与实验楼入口。档案等画面就绪再启动声音和镜头。首次准备仍需时间。' + link('查看测量方法和限制', 'blob/main/docs/plan/first-draw.md') },
    { kind: 'pr', state: '待实机', title: '档案重播准备与镜头卡顿', body: link('#126', 'pull/126') + ' 支持加载中返回，提前准备教室与街道。' + link('分段耗时和剩余长帧', 'blob/main/docs/plan/cinematic-performance.md') },
    { kind: 'merge', state: '已发布', title: 'v0.8.4 正式版', body: link('下载与发行说明', 'releases/tag/v0.8.4') + '　' + link('合并 #100', 'pull/100') + '　' + link('结局修复 #121', 'pull/121') + '　优化切换画质、教室回放和联机重连。四个平台的 6 个安装包均有校验值和构建记录。' + link('查看发行检查', 'actions/runs/50870925096') },
    { kind: 'pr', state: '已复拍', title: '粉笔盒松手、收手和黑板书写', body: link('#100 全部 25 项模型对照', 'blob/main/pictures/正侧面逐图复核/README.md') + '　修正三处手部动作后，285 格的平均色差均低于起点，仍无一格通过逐像素门槛。' + link('查看手部对照', 'blob/main/pictures/正侧面逐图复核/quick/preview-8.jpg') },
    { kind: 'pr', state: '审查中', title: '独立于主线统计', body: link('#111 Android 单包', 'pull/111') },
    { kind: 'merge', state: '已合并', title: '校园复查', body: link('#119', 'pull/119') + ' 跨日再看校园旧物，空抽屉也有三种细节。' },
    { kind: 'merge', state: '已合并', title: '快照附带调试安装包', body: link('#120', 'pull/120') + ' 登记 R-027：后续快照须附带同一源码构建的三档 Android 调试安装包，尚未实施。' },
    { kind: 'merge', state: '已合并', title: '抽屉字幕', body: link('#114', 'pull/114') + ' 翻出物品时清除过期独白。' },
    { kind: 'merge', state: '已合并', title: '冬季校园', body: link('#113', 'pull/113') + ' 雪人、天气、抽屉与巡察调整已进入主线。' + link('提交 76c3931', 'commit/76c3931ff7fc0c7306c928d26a1fb2fd93d36312') }
  ]
}
// 公开 API 不可用时展示的已核实发行记录
const KNOWN = [
  { tag_name: 'v0.8.4', published_at: '2026-12-21T20:21:52Z' },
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

  // 筛选与排序都写入网址，刷新或分享后还原
  const labels = { version: '全部版本', module: '全部模块', status: '全部状态', priority: '全部优先级' }
  for (const k in labels) {
    const choices = [...new Set(rows.map(r => r[k]))].sort(ORDER[k])
    $('#' + k).innerHTML = '<option value="">' + labels[k] + '</option>' + choices.map(s => '<option>' + esc(s) + '</option>').join('')
  }
  $('#sort').innerHTML = Object.entries(SORT_LABELS).map(([v, t]) => '<option value="' + v + '">' + t + '</option>').join('')
  for (const k of fields) change(k, params.get(k) || '')
  let sort = parseSort(params.get('sort'))
  const q = $('#q'), search = $('.search'), chips = $('#chips'), activeBox = $('#active'), live = $('#announce')
  // 搜索框有内容时显示清除按钮；按钮从无到有时弹出一次（pop 播完即移除，切回分区不重播）
  const setHas = on => {
    if (on && !search.classList.contains('has')) $('.clear', search).classList.add('pop')
    search.classList.toggle('has', on)
  }
  setHas(!!q.value)
  for (const k of fields.slice(1)) $('#' + k).onchange = () => render({ animate: true })
  q.oninput = () => { setHas(!!q.value); render({ typing: true }) }
  q.onkeydown = e => {
    if (e.key === 'Escape') {
      if (!q.value) return q.blur()
      e.preventDefault()
      q.value = ''
      q.oninput()
    } else if (e.key === 'ArrowDown' && $('#rows .row-btn')) {
      e.preventDefault()
      focusItem($('#rows .row-btn'))
    }
  }
  $('.search .clear').onclick = () => { q.value = ''; q.oninput(); q.focus() }
  $('.th').addEventListener('click', e => {
    const b = e.target.closest('[data-sort]')
    if (!b) return
    const key = b.dataset.sort
    sort = sort.key === key ? { key, dir: -sort.dir } : { key, dir: FIRST[key] }
    render({ animate: true })
    announce('排序：' + SORT_LABELS[sortValue(sort)])
  })
  $('#sort').onchange = () => {
    sort = parseSort($('#sort').value)
    render({ animate: true })
    announce('排序：' + SORT_LABELS[sortValue(sort)])
  }
  const toList = () => {
    const top = $('#list').getBoundingClientRect().top
    if (top < 60 || top > innerHeight * 0.55) $('#list').scrollIntoView({ behavior: motion(), block: 'start' })
  }
  $('#stats').onclick = e => {
    const b = e.target.closest('.stat')
    if (b) { change('status', b.dataset.state); render({ animate: true }); toList() }
  }
  $('#board').addEventListener('click', e => {
    const b = e.target.closest('.bar-row')
    if (!b) return
    change(b.dataset.key, val(b.dataset.key) === b.dataset.value ? '' : b.dataset.value)
    hideTip(); render({ animate: true }); toList()
  })

  // 已选筛选标签：逐个移除，或一次清除后在原处提供撤销
  const NAMES = { q: '搜索', version: '版本', module: '模块', status: '状态', priority: '优先级' }
  const cond = k => k === 'q' ? '“' + val('q').trim() + '”' : val(k)
  let undo = null, undoTimer = 0, shownChips = []
  function renderChips() {
    const keys = fields.filter(val)
    const open = !!(undo || keys.length)
    // 收起时保留原内容，让收起过程有内容可见
    if (open) {
      chips.innerHTML = undo
        ? '<p class="undo pop">' + icon.ok + '已清除 ' + undo.n + ' 个筛选条件<button type="button" data-undo>撤销</button><button type="button" class="x" data-dismiss aria-label="关闭提示">' + icon.close + '</button></p>'
        : keys.map(k => '<span class="fchip' + (shownChips.includes(k) ? '' : ' pop') + '">' + NAMES[k] + '：<b>' + esc(cond(k)) + '</b><button type="button" data-clear="' + k + '" aria-label="移除筛选：' + NAMES[k] + ' ' + esc(cond(k)) + '">' + icon.close + '</button></span>').join('') + '<button type="button" id="reset">清除筛选</button>'
    }
    shownChips = undo ? [] : keys
    activeBox.classList.toggle('open', open)
    activeBox.inert = !open
  }
  function clearAll() {
    const saved = Object.fromEntries(fields.filter(val).map(k => [k, val(k)]))
    const n = Object.keys(saved).length
    if (!n) return
    fields.forEach(k => change(k, ''))
    setHas(false)
    undo = { saved, n }
    render({ animate: true })
    armUndo()
    $('[data-undo]', chips).focus()
    announce('已清除 ' + n + ' 个筛选条件，显示全部 ' + total + ' 项')
  }
  function restore() {
    const { saved, n } = undo
    dropUndo()
    for (const k in saved) change(k, saved[k])
    setHas(!!val('q'))
    render({ animate: true })
    $('#reset').focus()
    announce('已恢复 ' + n + ' 个筛选条件，显示 ' + view.length + ' 项')
  }
  // 撤销提示保留 12 秒，指针或焦点停留时不消失
  function armUndo() {
    clearTimeout(undoTimer)
    undoTimer = setTimeout(() => {
      if (activeBox.matches(':hover, :focus-within')) return
      dropUndo()
      renderChips()
    }, 12000)
  }
  function dropUndo() { undo = null; clearTimeout(undoTimer) }
  activeBox.addEventListener('pointerleave', () => { if (undo) armUndo() })
  activeBox.addEventListener('focusout', () => { if (undo) armUndo() })
  activeBox.addEventListener('click', e => {
    const b = e.target.closest('button')
    if (!b) return
    if (b.dataset.clear) {
      const i = fields.filter(val).indexOf(b.dataset.clear)
      change(b.dataset.clear, '')
      if (b.dataset.clear === 'q') setHas(false)
      render({ animate: true })
      const left = $$('[data-clear]', chips)
      ;(left[Math.min(i, left.length - 1)] || q).focus()
    } else if (b.id === 'reset') clearAll()
    else if ('undo' in b.dataset) restore()
    else if ('dismiss' in b.dataset) { dropUndo(); renderChips(); q.focus() }
  })

  // 结果数等变化通过状态区播报，不移动焦点
  let liveTimer = 0
  function announce(text, delay = 120, region = live) {
    clearTimeout(liveTimer)
    liveTimer = setTimeout(() => { region.textContent = ''; setTimeout(() => { region.textContent = text }, 40) }, delay)
  }

  const haystack = r => [r.id, r.title, r.module, r.version, r.priority, r.status, r.original, r.criteria, r.reply, ...Object.keys(r.links), ...Object.values(r.links), ...r.pr.map(p => '#' + p)].join(' ').toLowerCase()
  const terms = () => val('q').trim().toLowerCase().split(/\s+/).filter(Boolean)
  // 行：整行可点，按钮在标题格里，表格语义保留给读屏
  const row = (r, i, ts) => '<div class="grid row s-' + KEY[r.status] + '" role="row" data-row="' + esc(r.id) + '" style="--i:' + Math.min(i, 14) + '">' +
    '<span role="cell"><code>' + hl(r.id, ts) + '</code></span>' +
    '<span role="cell" class="title"><button class="row-btn" type="button" data-id="' + esc(r.id) + '">' + hl(r.title, ts) + '</button>' + snippet(r, ts) + '</span>' +
    '<span role="cell"><span class="tag">' + hl(r.module, ts) + '</span></span><span role="cell" class="ver">' + hl(r.version, ts) + '</span>' +
    '<span role="cell" class="st">' + pill(r.status) + '</span><span role="cell">' + prio(r.priority) + '</span><span class="arrow" aria-hidden="true">' + icon.chev + '</span></div>'
  // 空结果：从有结果变为空时淡入一次；保持为空时（继续输入）只更新文字，不再闪动
  const emptyHTML = pop => {
    const list = fields.filter(val).map(k => k === 'q' ? '搜索' + cond(k) : NAMES[k] + ' ' + val(k))
    return '<div class="empty" role="row"><div class="empty-in' + (pop ? ' pop' : '') + '" role="cell">' + icon.search + '<strong>没有符合条件的事项</strong><span>当前条件：' + esc(list.join('、')) + '</span><button type="button" data-reset>清除筛选</button></div></div>'
  }
  // 行位移动画：保留下来的行滑到新位置，新出现的行淡入；输入搜索词时只淡入
  const positions = () => new Map($$('#rows .row').map(el => [el.dataset.row, el.getBoundingClientRect().top]))
  function flip(before, typing) {
    if (reduced()) return
    let n = 0
    for (const el of $$('#rows .row')) {
      const old = before.get(el.dataset.row), dy = old - el.getBoundingClientRect().top
      if (old === undefined || Math.abs(dy) > innerHeight) el.animate([{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], { duration: typing ? 180 : 320, delay: typing ? 0 : Math.min(n++, 10) * 22, easing: EASE, fill: 'backwards' })
      else if (!typing && Math.abs(dy) > 1) el.animate([{ transform: 'translateY(' + dy + 'px)' }, { transform: 'none' }], { duration: 420, easing: EASE })
    }
  }
  const focusItem = el => { el.focus({ preventScroll: true }); (el.closest('.row') || el).scrollIntoView({ block: 'nearest', behavior: motion() }) }
  $('#rows').addEventListener('click', e => { if (e.target.closest('[data-reset]')) clearAll() })

  function syncURL() {
    const p = new URLSearchParams(location.search)
    for (const k of fields) val(k) ? p.set(k, val(k)) : p.delete(k)
    sortValue(sort) === 'id' ? p.delete('sort') : p.set('sort', sortValue(sort))
    const qs = p.toString()
    history.replaceState(history.state, '', location.pathname + (qs ? '?' + qs : '') + location.hash)
  }
  let first = true, view = rows
  function render({ animate = false, typing = false } = {}) {
    syncURL()
    const ts = terms()
    view = sorted(rows.filter(r => fields.slice(1).every(k => !val(k) || r[k] === val(k)) && ts.every(t => haystack(r).includes(t))), sort)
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
    $$('.filters select').forEach(s => s.classList.toggle('set', s.id !== 'sort' && !!s.value))
    for (const h of $$('.th [data-col]')) h.dataset.col === sort.key ? h.setAttribute('aria-sort', sort.dir > 0 ? 'ascending' : 'descending') : h.removeAttribute('aria-sort')
    $('#sort').value = sortValue(sort)
    if (undo && fields.some(val)) dropUndo()
    renderChips()
    const count = $('#count'), text = view.length + ' / ' + total
    if (count.textContent !== text) {
      if (count.textContent && !reduced()) count.animate([{ scale: 1.22, color: '#eef4f3' }, { scale: 1 }], { duration: 380, easing: EASE })
      count.textContent = text
    }
    const before = first ? null : positions()
    $('#rows').classList.toggle('first', first)
    if (first) setTimeout(() => { $('#rows').classList.remove('first'); $('#stats').classList.remove('first') }, 1500)
    const wasEmpty = !!$('#rows .empty')
    $('#rows').innerHTML = view.map((r, i) => row(r, i, ts)).join('') || emptyHTML(!wasEmpty)
    if (before && (animate || typing)) flip(before, typing)
    if (!first) announce('显示 ' + view.length + ' 项，共 ' + total + ' 项', typing ? 700 : 150)
    first = false
  }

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
      return list.length ? '<div class="group s-' + k + '"><h3 class="group-head"><button type="button" aria-expanded="true" aria-controls="g-' + k + '">' + icon[k] + s + '<span>' + list.length + '</span><i class="caret" aria-hidden="true">' + icon.chev + '</i></button></h3><div class="fold" id="g-' + k + '"><div class="fold-in"><div class="cards">' + list.map(card).join('') + '</div></div></div></div>' : ''
    }).join('')

  // 分组折叠：收起后内容不可聚焦，展开与收起用网格行高过渡
  $('#review').addEventListener('click', e => {
    const b = e.target.closest('.group-head button')
    if (!b) return
    const open = b.getAttribute('aria-expanded') !== 'true'
    b.setAttribute('aria-expanded', open)
    const fold = $('#' + b.getAttribute('aria-controls'))
    fold.classList.toggle('closed', !open)
    fold.inert = !open
  })

  // 详情抽屉：上一项/下一项沿打开时的列表顺序；网址带 ?item= 可分享，浏览器返回即关闭
  const dialog = $('#detail'), byId = new Map(rows.map(r => [r.id, r]))
  dialog.innerHTML = '<div class="dlg"><div class="dlg-bar"><span class="grab" aria-hidden="true"></span><div class="dlg-nav">' +
    '<button type="button" class="ibtn" data-step="-1" aria-label="上一项" aria-keyshortcuts="ArrowLeft K" data-tip="上一项 ←">' + icon.prev + '</button>' +
    '<span class="pos"><span id="pos" aria-hidden="true"></span><span class="vh" id="pos-sr"></span></span>' +
    '<button type="button" class="ibtn" data-step="1" aria-label="下一项" aria-keyshortcuts="ArrowRight J" data-tip="下一项 →">' + icon.chev + '</button></div>' +
    '<button type="button" class="ibtn copy"></button><button type="button" class="ibtn close tip-end" aria-label="关闭" aria-keyshortcuts="Escape" data-tip="关闭 Esc">' + icon.close + '</button></div>' +
    '<div class="dlg-body" tabindex="-1"></div><p class="vh" role="status" id="dlg-live"></p></div>'
  const dlgBody = $('.dlg-body', dialog), dlgBar = $('.dlg-bar', dialog), copyBtn = $('.copy', dialog), dlgLive = $('#dlg-live')
  const [prevBtn, nextBtn] = $$('[data-step]', dialog)
  let nav = [], at = 0, source = 'table', opener = null, pushed = false, fromHistory = false
  const withItem = id => {
    const p = new URLSearchParams(location.search)
    id ? p.set('item', id) : p.delete('item')
    const qs = p.toString()
    return location.pathname + (qs ? '?' + qs : '') + location.hash
  }
  const itemEl = id => id && (source === 'review' ? $('#review .entry[data-id="' + CSS.escape(id) + '"]') : $('#rows .row[data-row="' + CSS.escape(id) + '"]'))
  const detailHTML = r => {
    const links = { ...r.links }
    r.pr.forEach(n => { links['PR #' + n] = 'pull/' + n })
    links['计划目录'] = 'tree/main/docs/plan'
    links['按编号查 Issue'] = issue(r.id)
    links['审查原文'] = 'blob/' + sha + '/' + review + '#L' + r.line
    const meta = [['模块', r.module], ['关联版本', r.version], ['原表状态', r.original], ['优先级', r.priority]]
    return '<div class="dlg-content"><div class="dlg-tags"><code>' + esc(r.id) + '</code>' + prio(r.priority) + pill(r.status) + '</div>' +
      '<h2 id="dlg-title">' + esc(r.title) + '</h2><dl class="meta">' + meta.map(([k, v]) => '<div><dt>' + k + '</dt><dd>' + esc(v) + '</dd></div>').join('') + '</dl>' +
      '<section><h3>整改答复</h3><p>' + esc(r.reply) + '</p></section><section><h3>验收标准</h3><p>' + esc(r.criteria) + '</p></section>' +
      '<section><h3>证据与索引</h3><div class="links">' + Object.entries(links).map(([k, v]) => link(k, v)).join('') + '</div></section></div>'
  }
  // 当前项在背后的列表里高亮并滚入视野，关闭后焦点回到这里
  function markCurrent(id) {
    for (const el of $$('.row.current, .entry.current')) el.classList.remove('current')
    const el = itemEl(id)
    if (!el) return
    el.classList.add('current')
    el.scrollIntoView({ block: 'nearest', behavior: motion() })
  }
  function fill(dir = 0) {
    const r = byId.get(nav[at])
    for (const [, k] of STATES) dialog.classList.toggle('s-' + k, k === KEY[r.status])
    dlgBody.innerHTML = detailHTML(r)
    dlgBody.scrollTop = 0
    $('#pos').textContent = (at + 1) + ' / ' + nav.length
    $('#pos-sr').textContent = '第 ' + (at + 1) + ' 项，共 ' + nav.length + ' 项'
    prevBtn.setAttribute('aria-disabled', at === 0)
    nextBtn.setAttribute('aria-disabled', at === nav.length - 1)
    copyBtn.className = 'ibtn copy'
    copyBtn.innerHTML = icon.link + '<span>复制链接</span>'
    markCurrent(r.id)
    if (dir && !reduced()) $('.dlg-content', dlgBody).animate([{ opacity: 0, translate: dir * 32 + 'px 0' }, { opacity: 1, translate: '0 0' }], { duration: 320, easing: EASE })
    return r
  }
  function openDetail(id, { from = 'table', push = true, wasPushed = push } = {}) {
    source = from
    nav = from === 'review' ? $$('#review .fold:not(.closed) .entry').map(e => e.dataset.id) : view.map(r => r.id)
    if (!nav.includes(id)) nav = sorted(rows, sort).map(r => r.id)
    at = nav.indexOf(id)
    if (push) history.pushState({ detail: 1 }, '', withItem(id))
    pushed = wasPushed
    fill()
    hideTip()
    dialog.classList.remove('closing')
    if (!dialog.open) dialog.showModal()
    dlgBody.focus({ preventScroll: true })
  }
  // 到达列表两端时内容轻微回弹并播报，不循环
  function step(d) {
    const i = at + d
    if (i < 0 || i >= nav.length) {
      if (!reduced()) {
        $('.dlg-content', dlgBody).animate([{ translate: '0 0' }, { translate: d * 10 + 'px 0' }, { translate: '0 0' }], { duration: 300, easing: 'cubic-bezier(.3,.7,.4,1)' })
        ;(d < 0 ? prevBtn : nextBtn).animate([{ scale: 1 }, { scale: 0.86 }, { scale: 1 }], { duration: 220, easing: EASE })
      }
      announce(d < 0 ? '已是第一项' : '已是最后一项', 0, dlgLive)
      return
    }
    at = i
    history.replaceState(history.state, '', withItem(nav[at]))
    const r = fill(d)
    announce('第 ' + (at + 1) + ' 项，共 ' + nav.length + ' 项：' + r.title, 80, dlgLive)
  }
  async function copyLink() {
    const url = location.origin + location.pathname + '?item=' + encodeURIComponent(nav[at]) + (source === 'review' ? '#review' : '')
    let ok = false
    try {
      await navigator.clipboard.writeText(url)
      ok = true
    } catch {
      // 剪贴板接口不可用时退回选中文本复制；文本框必须放在弹窗内才能获得焦点
      const t = Object.assign(document.createElement('textarea'), { value: url, readOnly: true, className: 'vh' })
      dialog.append(t)
      t.select()
      try { ok = document.execCommand('copy') } catch {}
      t.remove()
      copyBtn.focus({ preventScroll: true })
    }
    copyBtn.classList.toggle('done', ok)
    copyBtn.classList.toggle('fail', !ok)
    copyBtn.innerHTML = (ok ? icon.ok : icon.open) + '<span>' + (ok ? '已复制' : '复制失败') + '</span>'
    announce(ok ? '已复制链接' : '无法复制，请从地址栏复制链接', 0, dlgLive)
  }
  document.addEventListener('click', e => {
    const t = e.target.closest('[data-id]')
    if (!t || t.closest('dialog')) return
    opener = t
    openDetail(t.dataset.id, { from: t.closest('#review') ? 'review' : 'table' })
  })
  dialog.addEventListener('click', e => {
    const b = e.target.closest('button')
    if (!b) return
    if (b.dataset.step) step(+b.dataset.step)
    else if (b === copyBtn) copyLink()
    else if (b.matches('.close')) dismiss(dialog)
  })
  dialog.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing) return
    const d = { ArrowLeft: -1, ArrowRight: 1, k: -1, j: 1 }[e.key.length === 1 ? e.key.toLowerCase() : e.key]
    if (!d) return
    e.preventDefault()
    step(d)
  })
  dialog.addEventListener('close', () => {
    const id = nav[at]
    if (!fromHistory && new URLSearchParams(location.search).has('item')) pushed ? history.back() : history.replaceState(history.state, '', withItem(null))
    pushed = fromHistory = false
    for (const el of $$('.row.current, .entry.current')) el.classList.remove('current')
    const el = itemEl(id)
    const target = el ? (el.matches('.row') ? $('.row-btn', el) : el) : opener && opener.isConnected ? opener : $('#main')
    target.focus({ preventScroll: true })
    opener = null
    if (!el) return
    el.scrollIntoView({ block: 'nearest' })
    if (reduced()) return
    el.classList.remove('flash')
    void el.offsetWidth
    el.classList.add('flash')
  })
  // 一次性动效（回位闪光、新出现元素的弹出）播完或被中断就移除标记类：
  // 分区隐藏再显示时样式动画会从头播放，去掉标记才不会重播
  const spent = e => { if (e.target.classList) e.target.classList.remove('flash', 'pop') }
  document.addEventListener('animationend', spent)
  document.addEventListener('animationcancel', spent)
  // 窄屏底部弹层：按住顶部下拉超过阈值或快速下滑即关闭，否则弹回
  const sheet = matchMedia('(max-width: 760px)')
  let drag = null
  dlgBar.addEventListener('pointerdown', e => {
    if (!sheet.matches || e.button > 0 || e.target.closest('button')) return
    drag = { y: e.clientY, dy: 0, v: 0, t: e.timeStamp }
    dlgBar.setPointerCapture(e.pointerId)
  })
  dlgBar.addEventListener('pointermove', e => {
    if (!drag) return
    const dy = Math.max(0, e.clientY - drag.y)
    drag.v = (dy - drag.dy) / Math.max(1, e.timeStamp - drag.t)
    drag.dy = dy
    drag.t = e.timeStamp
    dialog.style.translate = '0 ' + dy + 'px'
  })
  const release = () => {
    if (!drag) return
    const { dy, v } = drag
    drag = null
    if (dy > 120 || (v > 0.5 && dy > 30)) return dismiss(dialog)
    dialog.style.translate = ''
    if (dy && !reduced()) dialog.animate([{ translate: '0 ' + dy + 'px' }, { translate: '0 0' }], { duration: 360, easing: 'cubic-bezier(.3,1.35,.5,1)' })
  }
  dlgBar.addEventListener('pointerup', release)
  dlgBar.addEventListener('pointercancel', release)
  // 前进后退时按网址打开或关闭详情
  function syncDetail() {
    const id = new URLSearchParams(location.search).get('item')
    if (id && byId.has(id)) {
      if (!dialog.open || dialog.classList.contains('closing') || nav[at] !== id) openDetail(id, { from: current === '#review' ? 'review' : 'table', push: false, wasPushed: !!(history.state && history.state.detail) })
    } else if (dialog.open) {
      fromHistory = true
      dismiss(dialog)
    }
  }

  // 版本与 CI
  $('#release').innerHTML = '<div class="section-head"><h2>版本与快照</h2>' + link('全部发布', 'releases') + '</div><div class="vers" id="versions">' + versionCards(KNOWN, false) + '</div>' +
    '<p class="sync" id="sync">正在核对 GitHub 公开发行列表…</p><p class="note">归档依据：' + link('2026-12-21 日报', 'blob/main/review/daily/2026-12-21.md') + '。关联版本用于追踪验收范围，不表示该版本已包含所有改动。</p>' +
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

  // 分区切换：视图过渡带方向感；已滚过头图时停在新分区开头，否则保持位置
  const TABS = ['#board', '#review', '#release']
  let requested = false, current = null
  function tab(animate = false) {
    const next = TABS.includes(location.hash) ? location.hash : '#board'
    if (next === current) return Promise.resolve()
    const from = current
    current = next
    const update = () => {
      for (const a of $$('.top nav a')) {
        const on = a.hash === next
        $(a.hash).hidden = !on
        a.classList.toggle('on', on)
        on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')
      }
      placeInd(ind.classList.contains('ready'))
      hideTip()
      if (next === '#release' && !requested) { requested = true; releases() }
      if (!from) return
      const head = getComputedStyle(header).position === 'sticky' ? header.offsetHeight : 0
      const y = $(next).getBoundingClientRect().top + scrollY - head - 16
      if (scrollY > y) scrollTo(0, y)
    }
    if (!animate || !from || reduced()) { update(); return Promise.resolve() }
    const dx = (TABS.indexOf(next) > TABS.indexOf(from) ? 1 : -1) * 28
    document.documentElement.style.setProperty('--dx', dx + 'px')
    if (!document.startViewTransition) {
      update()
      $(next).animate([{ opacity: 0, transform: 'translateX(' + dx + 'px)' }, { opacity: 1, transform: 'none' }], { duration: 380, easing: EASE })
      return Promise.resolve()
    }
    document.documentElement.classList.add('vt')
    const vt = document.startViewTransition(update)
    vt.finished.finally(() => document.documentElement.classList.remove('vt'))
    return vt.updateCallbackDone
  }
  const goTab = hash => {
    if (hash !== (TABS.includes(location.hash) ? location.hash : '#board')) history.pushState(null, '', hash)
    return tab(true)
  }
  window.onhashchange = () => tab(true)
  window.onpopstate = () => { tab(true); syncDetail() }
  $$('.top nav a').forEach(a => { a.onclick = e => { e.preventDefault(); goTab(a.hash) } })

  // 全局快捷键：在输入框或下拉框里、按住组合键或有弹窗打开时不响应
  const typing = el => el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)
  const items = () => current === '#review' ? $$('#review .fold:not(.closed) .entry') : current === '#board' ? $$('#rows .row-btn') : []
  function moveItem(d) {
    const list = items()
    if (!list.length) return
    const i = list.indexOf(document.activeElement)
    focusItem(i < 0 ? list[0] : list[Math.max(0, Math.min(list.length - 1, i + d))])
  }
  // 搜索框不在视野里时把列表标题滚到顶栏下方
  function revealSearch() {
    const r = q.getBoundingClientRect(), top = getComputedStyle(header).position === 'sticky' ? header.offsetHeight : 0
    if (r.top < top + 8 || r.bottom > innerHeight - 8) $('#list').scrollIntoView({ behavior: motion(), block: 'start' })
  }
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.isComposing || $('dialog[open]') || typing(e.target)) return
    const k = e.key.length === 1 ? e.key.toLowerCase() : e.key
    if (k === '/') {
      e.preventDefault()
      goTab('#board').then(() => { q.focus({ preventScroll: true }); q.select(); revealSearch() })
    } else if (k === '?') {
      e.preventDefault()
      openKeys()
    } else if (/^[123]$/.test(k)) {
      e.preventDefault()
      goTab(TABS[k - 1])
    } else if (k === 'j' || k === 'k') {
      e.preventDefault()
      moveItem(k === 'j' ? 1 : -1)
    } else if ((k === 'ArrowDown' || k === 'ArrowUp') && e.target.matches('.row-btn, .entry')) {
      e.preventDefault()
      if (k === 'ArrowUp' && current === '#board' && e.target === items()[0]) q.focus()
      else moveItem(k === 'ArrowDown' ? 1 : -1)
    }
  })
  render()
  tab()
  const item = params.get('item')
  if (item && byId.has(item)) openDetail(item, { from: current === '#review' ? 'review' : 'table', push: false })
  else if (item) history.replaceState(history.state, '', withItem(null))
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

// 快捷键说明：关闭后焦点回到打开前的位置
const keys = $('#keys')
let keysOpener = null
function openKeys() {
  keysOpener = document.activeElement
  $('#tip').classList.remove('show')
  keys.showModal()
}
$('.kbd-btn').onclick = openKeys
$('.close', keys).onclick = () => dismiss(keys)
keys.addEventListener('close', () => {
  if (keysOpener && keysOpener.isConnected && keysOpener !== document.body) keysOpener.focus({ preventScroll: true })
  keysOpener = null
})

for (const d of $$('dialog')) {
  let down = false
  d.addEventListener('cancel', e => { e.preventDefault(); dismiss(d) })
  d.addEventListener('close', () => { d.classList.remove('closing'); d.style.translate = '' })
  d.addEventListener('pointerdown', e => { down = e.target === d })
  d.addEventListener('click', e => { if (down && e.target === d) dismiss(d) })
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
  $('#rows').innerHTML = '<div class="empty" role="row"><div class="empty-in pop" role="cell">' + icon.open + '<strong>审查数据载入失败</strong><span>请检查网络后重新载入。</span><button type="button" onclick="location.reload()">重新载入</button></div></div>'
  console.error(e)
})
