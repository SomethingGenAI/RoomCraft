// End-to-end check of photo alignment in the real app (goals G1, G2, G5–G9, G12, and product drops).
//
// Needs Node Playwright with Chromium (not a repository dependency). Build and serve the web app,
// then run, for example:
//   npm --prefix web run build
//   python3 .agents/skills/webapp-testing/scripts/with_server.py --server "npm --prefix web run preview -- --port 4173 --strictPort" --port 4173 -- node eval/photo-alignment/e2e.cjs http://localhost:4173
// Writes eval/photo-alignment/results/e2e.json and screenshots to docs/screenshots/photo-alignment/.
// Positions are read from the photo canvas's data-pieces (plan cm) and data-camera test hooks.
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

/** Same pinhole model as web/src/pages/furnish/photo/camera.ts: plan cm to photo pixels. */
function projectPoint(camera, [x, y, z]) {
  const [a, b, c] = camera.rotation, t = Math.hypot(a, b, c)
  const [kx, ky, kz] = t ? [a / t, b / t, c / t] : [0, 0, 0], s = Math.sin(t), k = 1 - Math.cos(t)
  const m = [1 - k * (ky * ky + kz * kz), -s * kz + k * kx * ky, s * ky + k * kx * kz, s * kz + k * kx * ky, 1 - k * (kx * kx + kz * kz), -s * kx + k * ky * kz, -s * ky + k * kx * kz, s * kx + k * ky * kz, 1 - k * (kx * kx + ky * ky)]
  const d = [x - camera.centre[0], -(y - camera.centre[1]), z - camera.centre[2]]
  const l = [m[0] * d[0] + m[1] * d[1] + m[2] * d[2], m[3] * d[0] + m[4] * d[1] + m[5] * d[2], m[6] * d[0] + m[7] * d[1] + m[8] * d[2]]
  return { u: camera.width / 2 + camera.f * l[0] / l[2], v: camera.height / 2 + camera.f * l[1] / l[2] }
}

;(async () => {
  const browser = await chromium.launch()
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  const errors = [], requests = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => m.type() === 'error' && errors.push(m.text()))
  page.on('request', r => requests.push({ method: r.method(), url: r.url(), body: (r.postDataBuffer() || Buffer.alloc(0)).length }))

  // G12: the whole flow, from the sample room to the Furnish studio with the sample photos.
  await page.goto(BASE)
  await page.getByRole('button', { name: 'Create my room' }).click()
  await page.getByRole('button', { name: /Open 17 m/ }).click()
  await page.getByRole('button', { name: 'Continue to photos' }).click()
  await page.getByRole('button', { name: 'Use sample photos' }).click()
  await page.getByRole('button', { name: 'Sample photos added' }).waitFor()
  for (const name of ['Continue to ideas', 'See furniture picks', 'Start furnishing']) await page.getByRole('button', { name }).click()
  await page.getByRole('article', { name: 'LINNMON / ADILS' }).getByRole('button', { name: 'Add to plan' }).click()

  // G7: depth runs in a worker the first time a photo is shown; the page must stay responsive.
  await page.evaluate(() => {
    window.__depthLong = []
    new PerformanceObserver(list => { for (const e of list.getEntries()) window.__depthLong.push([e.startTime, Math.round(e.duration)]) }).observe({ type: 'longtask' })
  })
  const depthStart = Date.now()
  await page.getByRole('button', { name: 'Side by side' }).click()
  const status = page.locator('#photo-status')
  await page.waitForFunction(() => document.querySelector('#photo-status')?.textContent?.includes('fit good'))
  check('G12 sample photo aligned in the Furnish studio', (await status.textContent()).includes('fit good'), await status.textContent())
  // Opening the view costs one layout task with or without depth (measured with the model blocked);
  // G7 is about what depth adds once the photo is on screen.
  const photoShown = await page.evaluate(() => performance.now())
  await page.waitForFunction(() => /Depth (ready|unavailable|too uncertain)/.test(document.querySelector('#photo-status')?.textContent || ''), null, { timeout: 120000 })
  const depthMs = Date.now() - depthStart, allLong = await page.evaluate(() => window.__depthLong)
  const openingLong = allLong.filter(([start]) => start < photoShown).map(([, d]) => d), depthLong = allLong.filter(([start]) => start >= photoShown).map(([, d]) => d)
  results.measurements.depth = { readyAfterMs: depthMs, longTasksWhileDepthRuns: depthLong, longTasksOpeningTheView: openingLong, status: await status.textContent() }
  check('G7 depth ready in the background (< 10 s, no main-thread task > 50 ms while it runs)', /Depth ready/.test(await status.textContent()) && depthMs < 10000 && !depthLong.some(t => t > 50), results.measurements.depth)
  await page.screenshot({ path: path.join(SHOTS, 'side-by-side.png') })

  const photo = n => page.getByRole('img', { name: new RegExp(`^Room photo ${n}`) })
  const pieces = async (n = 1) => {
    const canvas = photo(n), box = await canvas.boundingBox()
    return JSON.parse(await canvas.getAttribute('data-pieces')).map(p => ({ ...p, x: box.x + p.x, y: box.y + p.y }))
  }
  let deskId = null // pieces are named after their preset (mock_desk_…), so remember the first one added
  const desk = async () => { const all = await pieces(); deskId ??= all.find(p => p.added)?.id; return all.find(p => p.id === deskId) }
  const at = async () => (await desk()).at

  // G1: a drag in the photo moves the one shared placement.
  const before = await at(), start = await desk()
  await page.mouse.move(start.x, start.y); await page.mouse.down()
  for (let i = 1; i <= 20; i++) await page.mouse.move(start.x + i * 1.5, start.y + i * 4)
  await page.mouse.up(); await page.waitForTimeout(250)
  const after = await at()
  check('G1 photo drag moves the shared placement', after[0] !== before[0] || after[1] !== before[1], { before, after })

  // G1: a 2D edit (arrow keys on the floor plan, 1 cm per press) moves the piece in the photo.
  const inPhoto = await desk()
  await page.getByRole('img', { name: /Floor plan:/ }).focus()
  for (let i = 0; i < 40; i++) await page.keyboard.press('ArrowUp')
  await page.waitForTimeout(250)
  const moved = await desk()
  check('G1 2D edit moves the piece in the photo', moved.at[1] === after[1] - 40 && Math.hypot(moved.x - inPhoto.x, moved.y - inPhoto.y) > 5,
    { plan: [after, moved.at], photoFrom: [inPhoto.x, inPhoto.y], photoTo: [moved.x, moved.y] })
  await page.screenshot({ path: path.join(SHOTS, 'after-drag.png') })

  // G8: only furniture this photo confirms may hide new pieces. The plan's desk chair is an estimate
  // without marks, so it must not be painted (it used to paste rug pixels over new furniture).
  // With depth, the photo alone decides what is in front: no plan box (e.g. a bed stored 88 cm tall
  // along its whole length) may cover new pieces or catch clicks (Luis's shelf report, 2 Dec).
  const painted = await pieces()
  check('G8 with depth, no plan box covers new furniture (not the unmarked chair, not the tall bed box)', !painted.some(p => !p.added), painted.map(p => p.id))

  // G2: the photo applies the same draft rules as 2D. Dropping the desk onto the bed is refused,
  // and while it hovers there the piece is outlined in red with a live warning.
  // The warning must not resize the photo: a resize moves the piece under the pointer and makes the
  // warning flicker on and off (the "jumping" Luis recorded on 2 Dec).
  // The bed is not painted with depth on, so find it on screen from the plan through the camera.
  const toScreen = async (n, u, v) => {
    const box = await photo(n).boundingBox(), scale = Math.min(box.width / W, box.height / H)
    return [box.x + (box.width - W * scale) / 2 + u * scale, box.y + (box.height - H * scale) / 2 + v * scale]
  }
  const bedPixel = projectPoint(JSON.parse(await photo(1).getAttribute('data-camera')), [240 + 146 / 2, 262 + 202 / 2, 45])
  const [bedX, bedY] = await toScreen(1, bedPixel.u, bedPixel.v)
  const placed = await at(), bed = { x: bedX, y: bedY }, from = await desk()
  const frameOf = async () => { const b = await photo(1).boundingBox(); return [b.x, b.y, b.width, b.height].map(Math.round).join(',') }
  const frames = new Set([await frameOf()])
  await page.mouse.move(from.x, from.y); await page.mouse.down()
  for (let i = 1; i <= 20; i++) {
    await page.mouse.move(from.x + (bed.x - from.x) * i / 20, from.y + (bed.y - from.y) * i / 20)
    frames.add(await frameOf())
  }
  await page.waitForTimeout(150)
  frames.add(await frameOf())
  const live = await page.locator('.photo-overlay-message.is-warning').textContent().catch(() => '')
  check('G6 photo keeps its size and position while the warning comes and goes', frames.size === 1, [...frames])
  await page.screenshot({ path: path.join(SHOTS, 'invalid-drag.png') })
  check('G2 invalid spot warned while dragging', /Releasing here keeps the piece where it was/.test(live), { live })
  await page.mouse.up(); await page.waitForTimeout(250)
  const alert = await page.locator('.furnish-error').textContent().catch(() => '')
  check('G2 overlap rejected in the photo like in 2D', /not applied/.test(alert) && JSON.stringify(await at()) === JSON.stringify(placed), { alert })

  // G2: a piece kept in place does not move when dragged in the photo.
  await page.getByRole('button', { name: /^In plan/ }).click()
  await page.getByRole('button', { name: 'Keep in place' }).click()
  const pinned = await at(), pin = await desk()
  await page.mouse.move(pin.x, pin.y); await page.mouse.down(); await page.mouse.move(pin.x + 40, pin.y + 40, { steps: 8 }); await page.mouse.up()
  await page.waitForTimeout(150)
  check('G2 kept-in-place piece stays put in the photo', JSON.stringify(await at()) === JSON.stringify(pinned), { pinned, now: await at() })
  await page.getByRole('button', { name: 'Allow moving' }).click()

  // G5: clear the sample marks and align the window photo by hand with 8 points.
  await page.getByRole('button', { name: 'Photos', exact: true }).click()
  await page.getByRole('button', { name: 'Adjust alignment' }).click()
  await page.getByRole('button', { name: 'Clear all' }).click()
  const clicks = JSON.parse(fs.readFileSync(path.join(__dirname, 'clicks/round1.json'), 'utf8')).photos.window.points
  const chosen = ['floor_0_0', 'dresser_floor_45_316', 'dresser_floor_45_415', 'desk_floor_281_153', 'desk_top_281_38', 'dresser_top_0_415', 'ceiling_340_0', 'radiator_top_186']
  const started = Date.now()
  for (const name of chosen) {
    await page.locator(`[data-reference="${referenceId(name)}"]`).click()
    await page.mouse.click(...await toScreen(1, clicks[name].u, clicks[name].v))
  }
  await page.waitForTimeout(200)
  const aligned = await status.textContent()
  check('G5 eight hand marks give a good alignment', /\(good\)/.test(aligned), { status: aligned, ms: Date.now() - started })
  await page.screenshot({ path: path.join(SHOTS, 'align-photo.png') })
  await page.getByRole('button', { name: 'Close alignment' }).click()

  // G6: frame times while dragging in side by side, CPU slowed down 4x, depth on.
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
  const frameTimes = await page.evaluate(() => {
    window.__run = false
    const f = window.__frames.slice(2).sort((a, b) => a - b)
    return { frames: f.length, p50: +f[f.length >> 1].toFixed(1), p95: +f[Math.floor(f.length * .95)].toFixed(1), max: +f.at(-1).toFixed(1), longTasks: window.__long }
  })
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 })
  results.measurements.dragFrames4x = frameTimes
  check('G6 p95 frame time <= 16.7 ms and no task > 50 ms (4x CPU slowdown, depth on)', frameTimes.p95 <= 16.8 && !frameTimes.longTasks.some(t => t > 50), frameTimes)

  // Drop a product onto an aligned photo: it lands at the floor point under the pointer (its centre).
  // G8: placed behind the real desk chair in the entry photo, depth makes the chair cover it.
  await page.getByRole('button', { name: 'Next room photo' }).click()
  await page.waitForFunction(() => /Depth ready/.test(document.querySelector('#photo-status')?.textContent || ''), null, { timeout: 120000 })
  await page.waitForTimeout(300)
  const known = new Set((await pieces(2)).map(p => p.id))
  const camera = JSON.parse(await photo(2).getAttribute('data-camera'))
  const target = projectPoint(camera, [270 + 73 / 2, 180 + 50 / 2, 0])
  const [dropX, dropY] = await toScreen(2, target.u, target.v)
  const transfer = await page.evaluateHandle(payload => { const data = new DataTransfer(); data.setData('application/roomcraft-product', payload); return data }, JSON.stringify({ productId: 'micke', finish: 'white' }))
  await photo(2).dispatchEvent('dragover', { dataTransfer: transfer, clientX: dropX, clientY: dropY })
  await photo(2).dispatchEvent('drop', { dataTransfer: transfer, clientX: dropX, clientY: dropY })
  await page.waitForTimeout(400)
  const micke = (await pieces(2)).find(p => p.added && !known.has(p.id))
  check('Product dropped on the photo lands at the floor point under the pointer', micke && Math.abs(micke.at[0] - 270) <= 1 && Math.abs(micke.at[1] - 180) <= 1, { at: micke?.at })
  await page.screenshot({ path: path.join(SHOTS, 'depth-behind-chair.png') })
  check('G8 real chair (not confirmed by the plan) hides the dropped desk behind it', micke?.depthHidden > 0, { depthHiddenCells: micke?.depthHidden })

  // G8: Luis's shelf (2 Dec): a TRAPPEDAL dropped beside the bed in the window photo (200, 230 cm), with
  // the bed in front of its lower right corner. The photo's own pixels (the bed) must show there. The
  // sample points lie on the shelf where the camera's ray first passes through the bed at mattress height.
  await page.getByRole('button', { name: 'Previous room photo' }).click()
  await page.waitForFunction(() => /Depth ready/.test(document.querySelector('#photo-status')?.textContent || ''), null, { timeout: 120000 })
  await page.waitForTimeout(300)
  const before1 = new Set((await pieces(1)).map(p => p.id))
  const window1 = JSON.parse(await photo(1).getAttribute('data-camera'))
  const spot = projectPoint(window1, [235, 245, 0]) // clear of the bed and the MICKE desk, also after rounding
  const [shelfX, shelfY] = await toScreen(1, spot.u, spot.v)
  const shelfData = await page.evaluateHandle(payload => { const data = new DataTransfer(); data.setData('application/roomcraft-product', payload); return data }, JSON.stringify({ productId: 'trappedal-shelf', finish: 'oak' }))
  await photo(1).dispatchEvent('dragover', { dataTransfer: shelfData, clientX: shelfX, clientY: shelfY })
  await photo(1).dispatchEvent('drop', { dataTransfer: shelfData, clientX: shelfX, clientY: shelfY })
  await page.waitForTimeout(400)
  const shelf = (await pieces(1)).find(p => p.added && !before1.has(p.id))
  const covered = await page.evaluate(async ({ points }) => {
    const c = document.querySelector('canvas[aria-label^="Room photo 1"]'), ctx = c.getContext('2d')
    const img = new Image(); img.src = '/sample-room/window.webp'; await img.decode()
    const ref = document.createElement('canvas'); ref.width = 623; ref.height = 830; ref.getContext('2d').drawImage(img, 0, 0)
    const dpr = devicePixelRatio, scale = Math.min(c.clientWidth / 623, c.clientHeight / 830)
    const left = (c.clientWidth - 623 * scale) / 2, top = (c.clientHeight - 830 * scale) / 2
    return points.map(([u, v]) => {
      const a = ctx.getImageData(Math.round((left + u * scale) * dpr), Math.round((top + v * scale) * dpr), 1, 1).data
      const b = ref.getContext('2d').getImageData(u, v, 1, 1).data
      return Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), Math.abs(a[2] - b[2]))
    })
  }, { points: [[265, 259, 20], [262, 258, 30]].map(p => projectPoint(window1, p)).map(q => [Math.round(q.u), Math.round(q.v)]) })
  await page.screenshot({ path: path.join(SHOTS, 'shelf-behind-bed.png') })
  check('G8 the bed in the photo covers a shelf standing behind it (photo pixels shown, within 20 levels)', shelf?.depthHidden > 0 && covered.every(d => d <= 20), { at: shelf?.at, depthHidden: shelf?.depthHidden, pixelDifference: covered })

  // G8: a table's contact shadow must not darken furniture in front of it (Luis, 2 Dec). In a fresh
  // page, so no earlier test piece stands in front: a LINNMON table behind the dresser in the window
  // photo; the sample points lie on its shadow, on the floor just in front of the table, where the
  // camera's ray first passes through the dresser.
  {
    const fresh = await browser.newPage({ viewport: { width: 1440, height: 900 } })
    fresh.on('request', r => requests.push({ method: r.method(), url: r.url(), body: (r.postDataBuffer() || Buffer.alloc(0)).length }))
    fresh.on('pageerror', e => errors.push(e.message))
    await fresh.goto(BASE)
    await fresh.getByRole('button', { name: 'Create my room' }).click()
    await fresh.getByRole('button', { name: /Open 17 m/ }).click()
    await fresh.getByRole('button', { name: 'Continue to photos' }).click()
    await fresh.getByRole('button', { name: 'Use sample photos' }).click()
    await fresh.getByRole('button', { name: 'Sample photos added' }).waitFor()
    for (const name of ['Continue to ideas', 'See furniture picks', 'Start furnishing']) await fresh.getByRole('button', { name }).click()
    await fresh.getByRole('button', { name: 'Photos', exact: true }).click()
    await fresh.waitForFunction(() => /Depth ready/.test(document.querySelector('#photo-status')?.textContent || ''), null, { timeout: 120000 })
    const canvas = fresh.getByRole('img', { name: /^Room photo 1/ })
    const cam = JSON.parse(await canvas.getAttribute('data-camera'))
    const box = await canvas.boundingBox(), scale = Math.min(box.width / W, box.height / H)
    const screen = q => [box.x + (box.width - W * scale) / 2 + q.u * scale, box.y + (box.height - H * scale) / 2 + q.v * scale]
    const [dropX, dropY] = screen(projectPoint(cam, [70, 145, 0]))
    const data = await fresh.evaluateHandle(payload => { const d = new DataTransfer(); d.setData('application/roomcraft-product', payload); return d }, JSON.stringify({ productId: 'linnmon', finish: 'white' }))
    await canvas.dispatchEvent('dragover', { dataTransfer: data, clientX: dropX, clientY: dropY })
    await canvas.dispatchEvent('drop', { dataTransfer: data, clientX: dropX, clientY: dropY })
    await fresh.waitForTimeout(400)
    // Click empty floor near the window so the table is not selected and no outline is drawn.
    await fresh.mouse.click(...screen(projectPoint(cam, [300, 40, 0])))
    await fresh.waitForTimeout(200)
    const table = JSON.parse(await canvas.getAttribute('data-pieces')).find(p => p.added)
    // Points on the shadow in front of the table whose camera ray passes through the dresser (plan box
    // 0..46 x 179..259 cm, 76 cm high, shrunk by 4 cm so edges do not count) before reaching the floor.
    const behindDresser = ([x, y]) => {
      const o = cam.centre, d = [x - o[0], y - o[1], -o[2]]
      const lo = [4, 183, 0], hi = [42, 255, 72]
      let near = 0, far = 1
      for (let k = 0; k < 3; k++) {
        if (Math.abs(d[k]) < 1e-9) { if (o[k] < lo[k] || o[k] > hi[k]) return false; continue }
        let t0 = (lo[k] - o[k]) / d[k], t1 = (hi[k] - o[k]) / d[k]
        if (t0 > t1) [t0, t1] = [t1, t0]
        near = Math.max(near, t0); far = Math.min(far, t1)
      }
      return near <= far
    }
    const candidates = [4, 8, 12, 16, 20, 24, 28, 32, 36].flatMap(dx => [2, 4].map(dy => [table?.at?.[0] + dx, table?.at?.[1] + 60 + dy, 0]))
    const points = candidates.filter(behindDresser).map(p => projectPoint(cam, p)).map(q => [Math.round(q.u), Math.round(q.v)])
    const diff = await fresh.evaluate(async ({ points }) => {
      const c = document.querySelector('canvas[aria-label^="Room photo 1"]'), ctx = c.getContext('2d')
      const img = new Image(); img.src = '/sample-room/window.webp'; await img.decode()
      const ref = document.createElement('canvas'); ref.width = 623; ref.height = 830; ref.getContext('2d').drawImage(img, 0, 0)
      const dpr = devicePixelRatio, scale = Math.min(c.clientWidth / 623, c.clientHeight / 830)
      const left = (c.clientWidth - 623 * scale) / 2, top = (c.clientHeight - 830 * scale) / 2
      return points.map(([u, v]) => {
        const a = ctx.getImageData(Math.round((left + u * scale) * dpr), Math.round((top + v * scale) * dpr), 1, 1).data
        const b = ref.getContext('2d').getImageData(u, v, 1, 1).data
        return Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), Math.abs(a[2] - b[2]))
      })
    }, { points })
    await fresh.screenshot({ path: path.join(SHOTS, 'table-behind-dresser.png') })
    // Median, because a point right on the dresser's outline can fall on either side at depth resolution.
    const medianDiff = [...diff].sort((a, b) => a - b)[Math.floor(diff.length / 2)]
    check('G8 a shadow does not darken the furniture in front of it (photo pixels shown, median difference <= 4 levels)', table && points.length >= 4 && medianDiff <= 4, { at: table?.at, medianDifference: medianDiff, pixelDifference: diff })
    await fresh.close()
  }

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
