// 开发看板回归检查。先按 README 构建并启动本地服务，再运行：
//   node docs/develop/check.js [看板网址] [截图目录]
// 需要可用的 Playwright 与 Chromium；任一检查失败时退出码为 1。
const { chromium } = require('playwright')
const base = process.argv[2] || 'http://127.0.0.1:8080/develop/'
const shots = process.argv[3]
let failed = 0
const check = (name, ok, detail = '') => {
  if (!ok) failed++
  console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? ' · ' + detail : ''))
}

;(async () => {
  const { rows } = await (await fetch(new URL('data.json', base))).json()
  const total = rows.length
  const states = ['已完成', '待验证', '未完成']
  const count = (k, v) => rows.filter(r => r[k] === v).length
  const haystack = r => [r.id, r.title, r.module, r.version, r.priority, r.status, r.original, r.criteria, r.reply, ...Object.keys(r.links), ...Object.values(r.links), ...r.pr.map(p => '#' + p)].join(' ').toLowerCase()
  const browser = await chromium.launch()
  const errors = []
  const open = async (options = {}, url = base) => {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, ...options })
    const page = await context.newPage()
    page.on('pageerror', e => errors.push(e.message))
    // GitHub 公开接口可能限流或被拦截，看板会回退到已核实记录，不计为脚本错误
    page.on('console', m => { if (m.type() === 'error' && !/api\.github\.com/.test(m.location().url || '')) errors.push(m.text() + ' ' + (m.location().url || '')) })
    await page.goto(url, { waitUntil: 'networkidle' })
    await settle(page)
    return page
  }
  // 等待入场动画、数字滚动与过渡结束（无限循环的动画不计）
  const settle = page => page.waitForFunction(() => !document.querySelector('[data-counting]') &&
    document.getAnimations().every(a => a.playState !== 'running' || a.effect.getComputedTiming().iterations === Infinity), null, { timeout: 10000 })
  const shot = async (page, name, full = true) => {
    if (!shots) return
    if (full) {
      // 先滚动一遍，让进入视口才展开的分布条完成展开
      const height = await page.evaluate(() => document.documentElement.scrollHeight)
      for (let y = 0; y < height; y += 500) { await page.evaluate(top => window.scrollTo(0, top), y); await page.waitForTimeout(60) }
    }
    await page.evaluate(() => window.scrollTo(0, 0))
    await page.waitForTimeout(100)
    await settle(page)
    await page.screenshot({ path: `${shots}/${name}.png`, fullPage: full })
  }
  const rowCount = page => page.locator('#rows .row').count()
  // 分区切换走视图过渡，等过渡和动画结束再核对
  const idle = (page, hash) => page.waitForFunction(h => (!h || !document.querySelector(h).hidden) && !document.documentElement.classList.contains('vt'), hash, { timeout: 10000 }).then(() => settle(page))
  const tabTo = async (page, hash) => { await page.click('.top nav a[href="' + hash + '"]'); await idle(page, hash) }
  const order = page => page.$$eval('#rows .row', els => els.map(e => e.dataset.row))
  const focused = (page, key) => page.evaluate(k => k ? document.activeElement.dataset[k] : document.activeElement.id, key)
  // 与看板相同的排序规则：同值按编号，非版本号排在最后
  const PROGRESS = ['未完成', '待验证', '已完成']
  const semver = v => { const m = /^v([\d.]+)$/.exec(v); return m && m[1].split('.').map(Number) }
  const cmp = {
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
  const tail = (key, r) => key === 'version' && !semver(r.version) ? 1 : 0
  const expected = (key, dir, list = rows) => [...list].sort((a, b) => tail(key, a) - tail(key, b) || dir * cmp[key](a, b) || cmp.id(a, b)).map(r => r.id).join()

  // 桌面：总览、分布、筛选组合与网址参数
  const page = await open({ deviceScaleFactor: shots ? 2 : 1 })
  check('载入全部事项', await rowCount(page) === total && await page.textContent('#count') === total + ' / ' + total, total + ' 项')
  const stats = await page.$$eval('.stat-value b', els => els.map(e => +e.textContent))
  check('统计卡数字', JSON.stringify(stats) === JSON.stringify([total, ...states.map(s => count('status', s))]), stats.join(' / '))
  check('入场动画结束且无常驻动画', await page.evaluate(() => document.getAnimations().every(a => a.playState !== 'running')) && await page.textContent('.progress-head b') === String(count('status', '已完成')))
  const label = await page.getAttribute('.segbar', 'aria-label')
  check('整体进度无障碍名称', states.every(s => label.includes(s + ' ' + count('status', s) + ' 项')), label)
  for (const key of ['module', 'priority', 'version']) {
    const bars = await page.$$eval('.bar-row[data-key="' + key + '"]', els => els.map(e => [e.dataset.value, +e.querySelector('.bar-num').textContent]))
    check('分布 ' + key, bars.length === new Set(rows.map(r => r[key])).size && bars.every(([v, n]) => n === count(key, v)), bars.map(b => b.join(' ')).join('，'))
  }
  await shot(page, '桌面-进度总览')

  await page.click('.stat[data-state="待验证"]')
  check('点击统计卡筛选状态', await page.inputValue('#status') === '待验证' && await rowCount(page) === count('status', '待验证') && await page.getAttribute('.stat[data-state="待验证"]', 'aria-pressed') === 'true')
  await page.selectOption('#version', 'v0.8.3')
  await page.selectOption('#priority', 'P1')
  const combo = rows.filter(r => r.status === '待验证' && r.version === 'v0.8.3' && r.priority === 'P1').length
  const params = new URL(page.url()).searchParams
  check('筛选组合与网址', await rowCount(page) === combo && params.get('status') === '待验证' && params.get('version') === 'v0.8.3' && params.get('priority') === 'P1', combo + ' 项 · ' + page.url().split('?')[1])

  await page.click('#reset')
  const first = await page.getAttribute('.bar-row[data-key="module"]', 'data-value')
  await page.hover('.bar-row[data-key="module"]')
  check('分布悬停提示', await page.isVisible('#tip') && (await page.textContent('#tip')).includes(first))
  await page.click('.bar-row[data-key="module"]')
  check('点击分布筛选模块', await page.inputValue('#module') === first && await rowCount(page) === count('module', first) && await page.getAttribute('.bar-row[data-key="module"]', 'aria-pressed') === 'true')
  if (shots) {
    await page.evaluate(() => window.scrollTo(0, document.querySelector('.dist').getBoundingClientRect().top + scrollY - 84))
    await page.hover('.bar-row[data-key="module"] >> nth=1')
    await page.waitForTimeout(200)
    await page.screenshot({ path: `${shots}/桌面-筛选与提示.png` })
  }
  await page.click('.bar-row[data-key="module"]')
  check('再次点击取消筛选', await page.inputValue('#module') === '' && await rowCount(page) === total)

  const term = rows[0].id.toLowerCase()
  await page.fill('#q', rows[0].id)
  check('搜索编号', await rowCount(page) === rows.filter(r => haystack(r).includes(term)).length)
  await page.fill('#q', '不存在的检索词zz')
  check('空结果说明当前条件', await page.isVisible('.empty') && await rowCount(page) === 0 && (await page.textContent('.empty')).includes('不存在的检索词zz'))
  await page.click('.empty [data-reset]')
  check('空结果一键清除并可撤销', await rowCount(page) === total && await page.inputValue('#q') === '' && await page.isVisible('#chips [data-undo]'))

  // 排序：列头切换方向并写入网址
  await page.click('.th [data-sort="priority"]')
  check('列头排序：优先级从高到低', (await order(page)).join() === expected('priority', 1) && await page.getAttribute('[data-col="priority"]', 'aria-sort') === 'ascending' && new URL(page.url()).searchParams.get('sort') === 'priority')
  await page.click('.th [data-sort="priority"]')
  check('再次点击反向排序', (await order(page)).join() === expected('priority', -1) && await page.getAttribute('[data-col="priority"]', 'aria-sort') === 'descending' && new URL(page.url()).searchParams.get('sort') === '-priority')
  await page.click('.th [data-sort="version"]')
  check('版本列首次点击为新版本在前', (await order(page)).join() === expected('version', -1) && await page.getAttribute('[data-col="version"]', 'aria-sort') === 'descending')
  await page.click('.th [data-sort="id"]')
  check('恢复按编号排序', (await order(page)).join() === expected('id', 1) && !new URL(page.url()).searchParams.has('sort'))

  // 已选筛选标签、逐个移除、清除后撤销
  await page.selectOption('#status', '待验证')
  await page.selectOption('#version', 'v0.8.3')
  const chipText = await page.$$eval('#chips .fchip', els => els.map(e => e.textContent))
  check('已选筛选标签', chipText.length === 2 && chipText.some(t => t.includes('待验证')) && chipText.some(t => t.includes('v0.8.3')), chipText.join('，'))
  await page.click('#chips [data-clear="version"]')
  check('移除单个筛选标签后焦点移到相邻标签', await page.inputValue('#version') === '' && await rowCount(page) === count('status', '待验证') && await focused(page, 'clear') === 'status')
  await page.selectOption('#priority', 'P1')
  const kept = await rowCount(page)
  await page.click('#reset')
  check('清除筛选后在原处提供撤销', await rowCount(page) === total && await page.inputValue('#status') === '' && await page.isVisible('#chips [data-undo]') && await focused(page, 'undo') === '')
  await page.waitForTimeout(400)
  check('状态区播报清除结果', (await page.textContent('#announce')).includes('已清除 2 个筛选条件'), await page.textContent('#announce'))
  await page.click('#chips [data-undo]')
  check('撤销恢复筛选', await page.inputValue('#status') === '待验证' && await page.inputValue('#priority') === 'P1' && await rowCount(page) === kept)
  await page.click('#reset')

  // 搜索：高亮、命中摘要、清除按钮与 Esc
  const word = '存档'
  await page.fill('#q', word)
  const hits = rows.filter(r => haystack(r).includes(word))
  const shown = hits.filter(r => [r.id, r.title, r.module, r.version].join(' ').includes(word)).length
  const marks = await page.$$eval('#rows mark', els => els.length)
  const snips = await page.$$eval('#rows .snip', els => els.length)
  check('搜索高亮与命中摘要', await rowCount(page) === hits.length && marks >= hits.length && snips === hits.length - shown, hits.length + ' 项 · 摘要 ' + snips + ' · 高亮 ' + marks)
  await page.waitForTimeout(900)
  check('状态区播报结果数', (await page.textContent('#announce')).includes('显示 ' + hits.length + ' 项'), await page.textContent('#announce'))
  check('搜索框清除按钮', await page.isVisible('.search .clear'))
  await page.click('.search .clear')
  check('清除搜索词并留在搜索框', await page.inputValue('#q') === '' && await rowCount(page) === total && await focused(page) === 'q')
  await page.keyboard.type('R-00')
  await page.keyboard.press('Escape')
  check('Esc 清除搜索词', await page.inputValue('#q') === '' && await rowCount(page) === total)
  await page.keyboard.press('ArrowDown')
  const f1 = await focused(page, 'id')
  await page.keyboard.press('ArrowDown')
  const f2 = await focused(page, 'id')
  await page.keyboard.press('ArrowUp')
  await page.keyboard.press('ArrowUp')
  check('方向键在搜索框与各行之间移动', f1 === rows[0].id && f2 === rows[1].id && await focused(page) === 'q', f1 + ' → ' + f2)

  // 详情：打开、内容、关闭后焦点返回
  await page.click('#rows .row')
  const r0 = rows[0]
  const href = await page.getAttribute('dialog .links a:last-child', 'href')
  check('详情内容', await page.isVisible('dialog[open]') && await page.textContent('#title') === r0.title && href.endsWith('#L' + r0.line), href)
  await shot(page, '桌面-详情', false)
  await page.keyboard.press('Escape')
  check('关闭详情并返回焦点', !(await page.isVisible('dialog[open]')) && await page.evaluate(() => document.activeElement.dataset.id) === r0.id)

  // 键盘操作分布行
  await page.focus('.bar-row[data-key="priority"]')
  const level = await page.getAttribute('.bar-row[data-key="priority"]', 'data-value')
  check('键盘焦点显示提示', await page.isVisible('#tip'))
  await page.keyboard.press('Enter')
  check('键盘筛选优先级', await page.inputValue('#priority') === level && await rowCount(page) === count('priority', level))
  await page.click('#reset')

  // 分区切换与返回
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight))
  await tabTo(page, '#review')
  const landing = await page.evaluate(() => [Math.round(document.querySelector('#review').getBoundingClientRect().top), document.querySelector('.top').offsetHeight, Math.round(scrollY)])
  check('切换到审查与整改', await page.isVisible('#review') && !(await page.isVisible('#board')) && await page.locator('.entry').count() === total)
  check('滚过头图后切换停在新分区开头', landing[2] > 0 && Math.abs(landing[0] - landing[1] - 16) <= 2, landing.join(' / '))
  const group = '.group-head button >> nth=0'
  await page.click(group)
  await settle(page)
  const folded = await page.evaluate(() => { const b = document.querySelector('.group-head button'), f = document.getElementById(b.getAttribute('aria-controls')); return [b.getAttribute('aria-expanded'), f.inert, Math.round(f.getBoundingClientRect().height)] })
  await page.click(group)
  await settle(page)
  const unfolded = await page.evaluate(() => { const b = document.querySelector('.group-head button'), f = document.getElementById(b.getAttribute('aria-controls')); return [b.getAttribute('aria-expanded'), f.inert, Math.round(f.getBoundingClientRect().height)] })
  check('审查分组折叠与展开', folded[0] === 'false' && folded[1] === true && folded[2] === 0 && unfolded[0] === 'true' && unfolded[1] === false && unfolded[2] > 0, folded.join('/') + ' → ' + unfolded.join('/'))
  await shot(page, '桌面-审查与整改')
  await tabTo(page, '#release')
  await page.waitForSelector('#sync.ok, #sync.off')
  check('切换到版本与 CI', await page.isVisible('#release') && await page.locator('.ver-card').count() === 2 && await page.locator('.ci-card').count() === 5)
  await shot(page, '桌面-版本与CI')
  await page.goBack()
  await idle(page, '#review')
  check('浏览器返回上一分区', await page.isVisible('#review') && !(await page.isVisible('#release')))
  await page.goBack()
  await idle(page, '#board')
  check('再次返回进度总览', await page.isVisible('#board'))
  const bar = await page.evaluate(() => [document.querySelector('.ind').getBoundingClientRect(), document.querySelector('.top nav a.on').getBoundingClientRect()].map(r => [Math.round(r.left), Math.round(r.width)]))
  check('分区指示条对齐当前分区', bar[0].join() === bar[1].join(), bar.map(b => b.join('/')).join(' · '))

  // 滚动：顶栏阴影与回到顶部
  await page.evaluate(() => window.scrollTo(0, 2400))
  await page.waitForTimeout(150)
  check('滚动后顶栏阴影与回到顶部按钮', await page.evaluate(() => document.querySelector('.top').classList.contains('scrolled')) && await page.isVisible('.totop'))
  await page.click('.totop')
  await page.waitForFunction(() => window.scrollY === 0, null, { timeout: 5000 }).catch(() => {})
  await page.waitForTimeout(400)
  check('回到顶部', await page.evaluate(() => window.scrollY) === 0 && !(await page.isVisible('.totop')))

  // 网址参数还原
  const restored = await open({}, base + '?status=' + encodeURIComponent('待验证') + '&priority=P1&sort=-version')
  const subset = rows.filter(r => r.status === '待验证' && r.priority === 'P1')
  check('网址参数还原筛选与排序', (await order(restored)).join() === expected('version', -1, subset) && await restored.inputValue('#priority') === 'P1' && await restored.getAttribute('[data-col="version"]', 'aria-sort') === 'descending')

  // 发行接口不可用时的回退
  const offline = await browser.newContext({ viewport: { width: 1280, height: 900 } })
  await offline.route('https://api.github.com/**', route => route.abort())
  const off = await offline.newPage()
  await off.goto(base + '#release', { waitUntil: 'networkidle' })
  await off.waitForSelector('#sync.off')
  const tags = await off.$$eval('.ver-tag', els => els.map(e => e.textContent))
  check('发行离线回退', tags.length === 2 && tags[0].startsWith('v') && tags[1].includes('-snapshot-'), tags.join('，'))

  // 数据载入失败
  const broken = await browser.newContext()
  await broken.route('**/data.json', route => route.fulfill({ status: 500, body: '' }))
  const bad = await broken.newPage()
  await bad.goto(base, { waitUntil: 'networkidle' })
  check('数据载入失败提示', await bad.isVisible('#base .chip.error') && await bad.isVisible('.empty button'))

  // 手机窄屏与减少动态效果
  const phone = await open({ viewport: { width: 390, height: 844 }, deviceScaleFactor: shots ? 2 : 1, isMobile: true, hasTouch: true, reducedMotion: 'reduce' })
  const still = await phone.evaluate(() => [document.getAnimations().length, ...[...document.querySelectorAll('.stat-value b')].map(b => +b.textContent)])
  check('减少动态效果时无动画且数字直接为最终值', still[0] === 0 && still.slice(1).join() === [total, ...states.map(s => count('status', s))].join(), still.join(' / '))
  for (const hash of ['#board', '#review', '#release']) {
    await tabTo(phone, hash)
    if (hash === '#release') await phone.waitForSelector('#sync.ok, #sync.off')
    const overflow = await phone.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    check('窄屏无横向溢出 ' + hash, overflow <= 0, overflow + 'px')
    await shot(phone, '手机-' + { '#board': '进度总览', '#review': '审查与整改', '#release': '版本与CI' }[hash])
  }
  await tabTo(phone, '#board')
  await phone.selectOption('#sort', '-priority')
  check('手机排序下拉', await phone.isVisible('#sort') && (await order(phone)).join() === expected('priority', -1))
  await phone.selectOption('#sort', 'id')
  await phone.click('#rows .row')
  const sheet = await phone.$eval('dialog', d => [d.getBoundingClientRect().bottom, innerHeight])
  check('手机详情为底部弹层', Math.abs(sheet[0] - sheet[1]) <= 2, sheet.join(' / '))
  if (shots) await phone.screenshot({ path: `${shots}/手机-详情.png` })

  check('无脚本错误', errors.length === 0, errors.join(' | '))
  await browser.close()
  console.log(failed ? failed + ' 项失败' : '全部通过')
  process.exit(failed ? 1 : 0)
})().catch(e => { console.error(e); process.exit(1) })
