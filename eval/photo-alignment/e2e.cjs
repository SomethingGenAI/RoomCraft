// End-to-end check of photo alignment in the real app (goals G1, G2, G5, G6, G9, G12).
//
// Needs Node Playwright with Chromium (not a repository dependency). Build and serve the web app,
// then run, for example:
//   npm --prefix web run build
//   python3 .agents/skills/webapp-testing/scripts/with_server.py --server "npm --prefix web run preview -- --port 4173 --strictPort" --port 4173 -- node eval/photo-alignment/e2e.cjs http://localhost:4173
// Writes eval/photo-alignment/results/e2e.json and screenshots to docs/screenshots/photo-alignment/.
const { chromium } = require('playwright')
const fs = require('node:fs')
const path = require('node:path')

const BASE = process.argv[2] || 'http://localhost:4173'
const ROOT = path.resolve(__dirname, '../..')
const SHOTS = path.join(ROOT, 'docs/screenshots/photo-alignment')
const W = 623, H = 830
fs.mkdirSync(SHOTS, { recursive: true })

const results = { base: BASE, checks: {}, measurements: {} }
function check(name, ok, detail) {
  results.checks[name] = { ok: !!ok, detail }
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ' · ' + JSON.stringify(detail) : ''}`)
}

/** Round-1 click names to the product's reference ids (same mapping as evaluation.test.ts). */
const SKETCH = { bed: [196, 291], nightstand: [154, 453], wardrobe: [0, 420], dresser: [0, 316], desk: [281, 38] }
function referenceId(name) {
  const p = name.split('_'), corner = (xmax, ymax) => [[0, 3], [1, 2]][xmax ? 1 : 0][ymax ? 1 : 0]
  if (p[0] === 'floor' || p[0] === 'ceiling') return `room:${p[0]}:${corner(p[1] !== '0', p[2] !== '0')}`
  if (p[0] === 'door') return `opening:sample_door:${p[2] === '152' ? 'start' : 'end'}`
  if (p[0] === 'radiator') return `obstacle:sample_radiator:top:${p[2] === '186' ? 3 : 2}`
  const [sx, sy] = SKETCH[p[0]]
  return `item:sample_${p[0]}:${p[1]}:${corner(Number(p[2]) !== sx, Number(p[3]) !== sy)}`
}

;(async () => {
  const browser = await chromium.launch()
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  const errors = [], requests = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => m.type() === 'error' && errors.push(m.text()))
  page.on('request', r => requests.push({ method: r.method(), url: r.url(), body: (r.postDataBuffer() || Buffer.alloc(0)).length }))

  // G12: the whole flow, from the sample room to Furnish with the sample photos.
  await page.goto(BASE)
  await page.getByRole('button', { name: 'Create my room' }).click()
  await page.getByRole('button', { name: /Open 17 m/ }).click()
  await page.getByRole('button', { name: 'Continue to photos' }).click()
  await page.getByRole('button', { name: 'Use sample photos' }).click()
  await page.getByRole('button', { name: 'Sample photos added' }).waitFor()
  for (const name of ['Continue to ideas', 'See furniture picks', 'Start furnishing']) await page.getByRole('button', { name }).click()
  await page.getByRole('region', { name: 'Add mock furniture' }).getByRole('button', { name: /^Desk/ }).click()
  await page.getByRole('button', { name: 'Measurements' }).click()
  await page.getByRole('button', { name: 'Side by side' }).click()
  const status = page.locator('#photo-status')
  await page.waitForFunction(() => document.querySelector('#photo-status')?.textContent?.includes('fit good'))
  check('G12 sample photo aligned in Furnish', (await status.textContent()).includes('fit good'), await status.textContent())
  await page.screenshot({ path: path.join(SHOTS, 'side-by-side.png') })

  const canvas = page.getByRole('img', { name: /^Room photo 1/ })
  const position = async () => [Number(await page.getByLabel('From left wall (cm)').inputValue()), Number(await page.getByLabel('From top wall (cm)').inputValue())]
  const pieces = async () => {
    const box = await canvas.boundingBox()
    return JSON.parse(await canvas.getAttribute('data-pieces')).map(p => ({ ...p, x: box.x + p.x, y: box.y + p.y }))
  }
  const desk = async () => (await pieces()).find(p => p.added)

  // G1: a drag in the photo moves the one shared placement; the 2D fields follow.
  const before = await position(), start = await desk()
  await page.mouse.move(start.x, start.y); await page.mouse.down()
  for (let i = 1; i <= 20; i++) await page.mouse.move(start.x + i * 1.5, start.y + i * 4)
  await page.mouse.up(); await page.waitForTimeout(200)
  const after = await position()
  check('G1 photo drag updates the 2D placement', after[0] !== before[0] || after[1] !== before[1], { before, after })

  // G1: an edit in 2D moves the piece in the photo.
  // Move it towards the window by 55 cm through the 2D fields; the target spot is free.
  await page.waitForTimeout(300)
  const inPhoto = await desk(), target = after[1] - 55
  await page.getByLabel('From top wall (cm)').fill(String(target))
  await page.waitForTimeout(300)
  const moved = await desk(), now = await position()
  check('G1 2D edit moves the piece in the photo', now[1] === target && Math.hypot(moved.x - inPhoto.x, moved.y - inPhoto.y) > 5,
    { plan: now, photoFrom: inPhoto, photoTo: moved })
  await page.screenshot({ path: path.join(SHOTS, 'after-drag.png') })

  // G8: only furniture this photo confirms may hide new pieces. The plan's desk chair is an estimate
  // without marks, so it must not be painted (it used to paste rug pixels over new furniture).
  const painted = (await pieces()).map(p => p.id)
  check('G8 unconfirmed plan chair does not cover new furniture', !painted.includes('sample_chair') && painted.includes('sample_bed'), painted)

  // G2: the photo applies the same draft rules as 2D. Dropping the desk onto the bed is refused,
  // and while it hovers there the piece is outlined in red with a live warning.
  const placed = await position(), bed = (await pieces()).find(p => p.id === 'sample_bed'), from = await desk()
  await page.mouse.move(from.x, from.y); await page.mouse.down()
  for (let i = 1; i <= 20; i++) await page.mouse.move(from.x + (bed.x - from.x) * i / 20, from.y + (bed.y - from.y) * i / 20)
  await page.waitForTimeout(150)
  const live = await page.locator('.photo-footer [role=alert]').textContent().catch(() => '')
  await page.screenshot({ path: path.join(SHOTS, 'invalid-drag.png') })
  check('G2 invalid spot warned while dragging', /Releasing here keeps the piece where it was/.test(live), { live })
  await page.mouse.up(); await page.waitForTimeout(200)
  const alert = await page.locator('.furnish-error').textContent().catch(() => '')
  check('G2 overlap rejected in the photo like in 2D', /not applied/.test(alert) && JSON.stringify(await position()) === JSON.stringify(placed), { alert })

  // G2: a piece kept in place does not move when dragged in the photo.
  await page.getByRole('button', { name: 'Keep in place' }).click()
  const pinned = await position(), pin = await desk()
  await page.mouse.move(pin.x, pin.y); await page.mouse.down(); await page.mouse.move(pin.x + 40, pin.y + 40, { steps: 8 }); await page.mouse.up()
  check('G2 kept-in-place piece stays put in the photo', JSON.stringify(await position()) === JSON.stringify(pinned), { pinned, now: await position() })
  await page.getByRole('button', { name: 'Allow moving' }).click()

  // G5: clear the sample marks and align the window photo by hand with 8 points.
  await page.getByRole('button', { name: 'Photos', exact: true }).click()
  await page.getByRole('button', { name: 'Adjust alignment' }).click()
  await page.getByRole('button', { name: 'Clear all' }).click()
  const clicks = JSON.parse(fs.readFileSync(path.join(__dirname, 'clicks/round1.json'), 'utf8')).photos.window.points
  const chosen = ['floor_0_0', 'dresser_floor_45_316', 'dresser_floor_45_415', 'desk_floor_281_153', 'desk_top_281_38', 'dresser_top_0_415', 'ceiling_340_0', 'radiator_top_186']
  const box = await canvas.boundingBox(), scale = Math.min(box.width / W, box.height / H)
  const left = box.x + (box.width - W * scale) / 2, top = box.y + (box.height - H * scale) / 2
  const started = Date.now()
  for (const name of chosen) {
    await page.locator(`[data-reference="${referenceId(name)}"]`).click()
    await page.mouse.click(left + clicks[name].u * scale, top + clicks[name].v * scale)
  }
  await page.waitForTimeout(200)
  const aligned = await status.textContent()
  check('G5 eight hand marks give a good alignment', /\(good\)/.test(aligned), { status: aligned, ms: Date.now() - started })
  await page.screenshot({ path: path.join(SHOTS, 'align-photo.png') })
  await page.getByRole('button', { name: 'Done' }).click()

  // G6: frame times while dragging in side by side, CPU slowed down 4x.
  await page.getByRole('button', { name: 'Side by side' }).click(); await page.waitForTimeout(300)
  const cdp = await page.context().newCDPSession(page)
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 })
  await page.evaluate(() => {
    window.__frames = []; window.__long = []
    new PerformanceObserver(list => { for (const e of list.getEntries()) window.__long.push(Math.round(e.duration)) }).observe({ type: 'longtask' })
    let last = performance.now()
    const tick = t => { window.__frames.push(t - last); last = t; if (window.__run) requestAnimationFrame(tick) }
    window.__run = true; requestAnimationFrame(tick)
  })
  const d = await desk()
  await page.mouse.move(d.x, d.y); await page.mouse.down()
  for (let i = 1; i <= 60; i++) await page.mouse.move(d.x + Math.sin(i / 6) * 40, d.y + i * .8)
  await page.mouse.up(); await page.waitForTimeout(300)
  const frames = await page.evaluate(() => {
    window.__run = false
    const f = window.__frames.slice(2).sort((a, b) => a - b)
    return { frames: f.length, p50: +f[f.length >> 1].toFixed(1), p95: +f[Math.floor(f.length * .95)].toFixed(1), max: +f.at(-1).toFixed(1), longTasks: window.__long }
  })
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 })
  results.measurements.dragFrames4x = frames
  check('G6 p95 frame time <= 16.7 ms and no task > 50 ms (4x CPU slowdown)', frames.p95 <= 16.8 && !frames.longTasks.some(t => t > 50), frames)

  // G9: no photo data leaves the browser. Only the app's own static files are fetched.
  const origin = new URL(BASE).origin
  const outside = requests.filter(r => !r.url.startsWith(origin) && !r.url.startsWith('data:') && !r.url.startsWith('blob:'))
  const uploads = requests.filter(r => r.method !== 'GET' || r.body > 0)
  results.measurements.requests = { total: requests.length, outside: outside.map(r => r.url), uploads: uploads.map(r => `${r.method} ${r.url}`) }
  check('G9 no uploads and no requests to other hosts', !outside.length && !uploads.length, results.measurements.requests)

  check('no page errors', !errors.length, errors)
  fs.writeFileSync(path.join(__dirname, 'results/e2e.json'), JSON.stringify(results, null, 1) + '\n')
  await browser.close()
  process.exit(Object.values(results.checks).every(c => c.ok) ? 0 : 1)
})()
