import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import { chromium } from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';

const base = 'http://127.0.0.1:8069';
const logs = new URL('./logs/', import.meta.url).pathname;
const browser = await chromium.launch({ channel: 'chrome' });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  const response = await page.goto(base, { waitUntil: 'domcontentloaded' });
  assert(response.ok());
  const markup = await response.text();
  const asset = markup.match(/src="(\/assets\/[^"]+)/)[1];
  assert.equal((await fetch(base + asset)).status, 200);
  assert.equal(await (await fetch(base + '/studio/view')).text(), markup);
  await page.getByRole('heading', { name: '织样预览' }).waitFor();

  const cloth = page.getByRole('button', { name: /织样画布/ });
  const picture = page.locator('.fabric-raster');
  const raster = () => picture.evaluate(canvas => canvas.toDataURL());
  const front = await raster();
  await page.screenshot({ path: logs + 'desktop.png', fullPage: true });
  await page.getByRole('button', { name: '反面', exact: true }).click();
  assert.notEqual(await raster(), front);
  const bounds = await cloth.boundingBox();
  await cloth.click({ position: { x: bounds.width / 64, y: bounds.height / 48 } });
  assert.equal(await page.getByTestId('active-cell').textContent(), '第 1 行 · 第 32 根经线');
  await cloth.press('ArrowRight');
  assert.equal(await page.getByTestId('active-cell').textContent(), '第 1 行 · 第 31 根经线');
  console.log('织造 → 正反面检查：翻面更换实际织点像素，画布左端及右方向键分别映射到第 32、31 根经线。');

  const issue = page.locator('.issue-button[data-side="back"][data-row="12"]');
  assert.equal(await issue.count(), 1);
  assert(Number(await issue.getAttribute('data-length')) > 6);
  await page.getByRole('button', { name: '正面', exact: true }).click();
  await issue.click();
  assert.equal(await page.getByRole('button', { name: '反面', exact: true }).getAttribute('aria-pressed'), 'true');
  assert.equal(await page.getByLabel('提花行').inputValue(), '11');
  assert.equal(await page.getByLabel('提花行').evaluate(select => select === document.activeElement), true);
  const beforeRepair = await raster();
  await page.screenshot({ path: logs + 'back-float.png', fullPage: true });
  await page.getByRole('button', { name: '本行改用平纹' }).click();
  assert.equal(await issue.count(), 0);
  assert.notEqual(await raster(), beforeRepair);
  await page.getByRole('button', { name: '正面', exact: true }).click();
  assert.notEqual(await raster(), front);
  console.log('浮线检查 → 提花指令 → 织样：告警跳转至第 12 行并翻至反面，改为平纹后该告警消失且正反面像素均更新。');

  const overlay = page.locator('.fabric-overlay');
  const alpha = row => overlay.evaluate((canvas, index) => canvas.getContext('2d').getImageData(12, 24 * index + 12, 1, 1).data[3], row);
  await page.getByRole('button', { name: '单步织造', exact: true }).click();
  assert.match(await page.getByTestId('replay-progress').textContent(), /第 10–15 行 · 已织 1\/6 行/);
  assert.equal(await alpha(7), 0);
  assert((await alpha(10)) > 180);
  await page.getByRole('button', { name: '局部重放', exact: true }).click();
  await page.waitForFunction(() => document.querySelector('[data-testid="replay-progress"]').textContent.endsWith('6/6 行'));
  assert.equal(await alpha(10), 0);
  console.log('提花行 → 局部织造：第 12 行的重放边界是 10–15 行，单步推进 1/6，自动播放到 6/6；所选范围外像素未遮挡。');

  await page.getByRole('button', { name: '全幅织造', exact: true }).click();
  assert.match(await page.getByTestId('replay-progress').textContent(), /第 1–24 行 · 已织 [01]\/24 行/);
  await page.getByRole('button', { name: '暂停织造', exact: true }).click();
  const paused = await page.getByTestId('replay-progress').textContent();
  await page.getByRole('button', { name: '单步织造', exact: true }).click();
  assert.notEqual(await page.getByTestId('replay-progress').textContent(), paused);
  await page.getByRole('button', { name: '退出织造预览', exact: true }).click();
  assert.equal(await page.getByTestId('replay-progress').textContent(), '当前第 12 / 24 行');
  console.log('全幅织造独立使用第 1–24 行，暂停后可手动织下一行并退出预览。');

  await page.getByLabel('经线根数').selectOption('24');
  assert.equal(await picture.getAttribute('width'), '576');
  await page.getByLabel('定位经线').selectOption('0');
  const beforeDye = await raster();
  await page.getByRole('button', { name: '经线 焦铜棕', exact: true }).click();
  assert.notEqual(await raster(), beforeDye);
  await page.getByRole('button', { name: '反面', exact: true }).click();
  const downloadPng = page.waitForEvent('download');
  await page.getByRole('button', { name: /当前反面 PNG/ }).click();
  const png = await downloadPng;
  assert(png.suggestedFilename().endsWith('-反面.png'));
  const pngPath = logs + 'sample-back.png';
  await png.saveAs(pngPath);
  const bytes = await fs.readFile(pngPath);
  assert.equal(bytes.readUInt32BE(16), 960);
  assert.equal(bytes.readUInt32BE(20), 960);
  const verify = await page.evaluate(async pngBytes => {
    const image = await createImageBitmap(new Blob([new Uint8Array(pngBytes)], { type: 'image/png' }));
    const draw = document.createElement('canvas');
    draw.width = image.width;
    draw.height = image.height;
    const context = draw.getContext('2d');
    context.drawImage(image, 0, 0);
    const display = document.querySelector('.fabric-raster').getContext('2d');
    return [[0, 0], [11, 14], [23, 11]].map(([end, row]) => {
      const exported = context.getImageData(end * 40 + 21, row * 40 + 21, 1, 1).data;
      const visible = display.getImageData(end * 24 + 12, row * 24 + 12, 1, 1).data;
      return { exported: Array.from(exported), visible: Array.from(visible) };
    });
  }, [...bytes]);
  for (const { exported, visible } of verify) {
    assert(exported.slice(0, 3).every((component, channel) => Math.abs(component - visible[channel]) <= 24));
  }
  const downloadJson = page.waitForEvent('download');
  await page.getByRole('button', { name: /提花指令 JSON/ }).click();
  const jsonFile = await downloadJson;
  const draft = JSON.parse(await fs.readFile(await jsonFile.path(), 'utf8'));
  assert.equal(draft.warp[0], 2);
  assert.equal(draft.warp.length, 24);
  assert.equal(draft.picks.length, 24);
  assert(draft.picks[11].lift.every((up, end) => up === ((end + 11) % 2 === 0)));
  console.log('经线与提花指令 → 导出：24 × 24 织点生成 960 × 960 PNG，抽检反面颜色与当前画布一致。JSON 保留染色及第 12 行平纹指令。');

  await page.setViewportSize({ width: 375, height: 860 });
  await page.screenshot({ path: logs + 'mobile.png', fullPage: true });
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  assert.deepEqual(pageErrors, []);
  console.log('375px 视窗无横向溢出，无页面异常。');
} finally {
  await browser.close();
}
