import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs'

const url = process.argv[2] ?? 'http://127.0.0.1:8061'
console.log('URL', url)
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const issues = []
try {
  const page = await browser.newPage({viewport: {width: 1360, height: 1040}, acceptDownloads: true})
  page.on('pageerror', error => issues.push(error.message))
  page.on('console', message => { if (message.type() === 'error') issues.push(message.text()) })
  const canvas = page.locator('canvas')
  const ready = () => page.waitForFunction(() => !document.querySelector('button.download')?.disabled)
  const capture = () => canvas.evaluate(node => {
    const p = node.getContext('2d').getImageData(0, 0, node.width, node.height).data
    let hash = 0
    for (let i = 0; i < p.length; i++) hash = Math.imul(hash ^ p[i], 16777619)
    return [node.width, node.height, hash]
  })
  await page.goto(url)
  await canvas.waitFor({ state: 'visible' })
  await ready()
  assert.equal(await page.locator('.frame').count(), 9)
  const start = await capture()
  assert.deepEqual(start.slice(0,2), [640,400])
  await page.screenshot({path: 'logs/desktop.png', fullPage: true})

  await page.getByRole('button', {name: '当前原照', exact: true}).click()
  const center = await capture()
  const corner = page.getByRole('button', {name: '原照 1 静物 1'})
  await corner.click()
  assert.equal(await corner.getAttribute('aria-pressed'), 'true')
  assert.equal(await page.getByRole('slider', {name:'水平视角'}).inputValue(), '-1')
  assert.equal(await page.getByRole('slider', {name:'垂直视角'}).inputValue(), '-1')
  assert.notDeepEqual(await capture(), center)
  console.log('photos → array → preview. First photo highlights the corner, sets both axes to -1 and switches displayed source pixels.')

  await page.getByRole('button', {name: '重聚焦', exact: true}).click()
  await ready()
  const cornerResult = await capture()
  assert.notDeepEqual(cornerResult, start)
  await page.getByRole('button', {name: '回到中央'}).click()
  await ready()
  assert.deepEqual(await capture(), start)
  const xAxis = page.getByRole('slider', {name:'水平视角'})
  await xAxis.fill('0.35')
  await ready()
  const afterView = await capture()
  assert.notDeepEqual(afterView, start)
  assert.equal(await page.getByRole('button', {name: '原照 5 静物 5'}).getAttribute('aria-pressed'), 'true')
  console.log('array → preview. Fractional horizontal viewpoint changes reconstructed pixels without changing which original camera is nearest.')

  await page.getByRole('button', {name: '近景'}).click()
  await ready()
  assert.notDeepEqual(await capture(), afterView)
  const beforeAperture = await capture()
  await page.getByRole('slider', {name:'虚拟光圈大小'}).fill('1.45')
  await ready()
  assert.notDeepEqual(await capture(), beforeAperture)
  await page.getByRole('button', {name: '回到中央'}).click()
  await page.getByRole('button', {name: '中景'}).click()
  await ready()
  await page.getByRole('button', {name: '在画面选焦'}).click()
  const bounds = await canvas.boundingBox()
  assert(bounds)
  const beforePick = await page.getByRole('slider', {name: '焦平面深度'}).inputValue()
  let picked = false
  for (const [x, y] of [[340,273],[316,211],[408,164],[370,277],[116,285],[335,136]]) {
    await canvas.click({position:{x:bounds.width*x/640,y:bounds.height*y/400}})
    if (await page.locator('.focus-panel p').innerText().then(value => value.includes('支持度'))) {
      picked = true
      break
    }
  }
  assert(picked)
  const focus = await page.getByRole('slider', {name: '焦平面深度'}).inputValue()
  assert.notEqual(focus, beforePick)
  await ready()
  console.log('focus → preview. Near preset and aperture separately change the raster. Point picking accepted a supported depth:', focus)

  const focusHash = await capture()
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', {name: '下载当前画面'}).click()])
  const png = (await readFile(await download.path())).toString('base64')
  const roundTrip = await page.evaluate(async b64 => {
    const raw = await fetch('data:image/png;base64,' + b64).then(res => res.blob())
    const bitmap = await createImageBitmap(raw)
    const canvas = document.createElement('canvas')
    canvas.width = bitmap.width
    canvas.height = bitmap.height
    const ctx = canvas.getContext('2d', {willReadFrequently:true})
    ctx.drawImage(bitmap, 0, 0)
    let hash = 0
    for (const i of ctx.getImageData(0, 0, bitmap.width, bitmap.height).data) hash = Math.imul(hash ^ i, 16777619)
    return [bitmap.width,bitmap.height,hash]
  }, png)
  assert.deepEqual(roundTrip, focusHash)
  await download.saveAs('logs/preview.png')
  console.log('preview → delivery. Download PNG dimensions and complete decoded pixel hash equal on-screen canvas.')

  const input = page.getByLabel('导入照片')
  await input.setInputFiles([{name:'one.png', mimeType:'image/png', buffer:Buffer.from(png,'base64')}])
  await page.getByRole('alert').waitFor()
  assert.deepEqual(await capture(), focusHash)
  const study = new URL('../../origin-project/jdk-061/public/study/', import.meta.url)
  const files = await Promise.all(Array.from({length:9}, async (_, i) => ({
    name: `frame-${i}.webp`, mimeType: 'image/webp', buffer: await readFile(new URL(`view-${i}.webp`,study)),
  })))
  await input.setInputFiles(files)
  await page.getByRole('heading', {name: '自定义 3 × 3 阵列'}).waitFor()
  await ready()
  assert.deepEqual(await capture(), start)
  console.log('photos → array/focus/preview. Invalid one-photo import preserves the session, a fresh nine-photo set resets optical settings and produces the same initial pixels with the same inputs.')

  const mobile = await browser.newPage({viewport: {width: 375, height: 850}})
  await mobile.goto(url)
  await mobile.waitForFunction(() => !document.querySelector('button.download')?.disabled)
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth),375)
  await mobile.screenshot({path: 'logs/mobile.png', fullPage: true})
  assert.deepEqual(issues, [])
  console.log('375px mobile layout has no horizontal overflow. Screenshots logs/desktop.png, logs/mobile.png. Console/page errors: 0.')
} finally {
  await browser.close()
}
