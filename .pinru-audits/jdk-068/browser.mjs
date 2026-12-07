import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';

const logs = path.join(path.dirname(fileURLToPath(import.meta.url)), 'logs');
const url = 'http://127.0.0.1:8068';
const browser = await chromium.launch({ channel: 'chrome', args: ['--autoplay-policy=no-user-gesture-required'] });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const response = await page.goto(url);
  assert.ok(response.ok());
  const html = await response.text();
  const asset = html.match(/src="(\/assets\/[^"]+)/)[1];
  assert.ok((await fetch(url + asset)).ok);
  assert.equal(await (await fetch(url + '/deep-link')).text(), html);
  await page.getByRole('heading', { name: '《闭馆之后》' }).waitFor();
  await page.screenshot({ path: path.join(logs, 'desktop.png') });
  const monitor = page.locator('.film-window canvas');
  const initialFrame = await monitor.evaluate((canvas) => canvas.toDataURL());
  const lane = await page.locator('.lanes').boundingBox();
  const laneY = lane.y + lane.height / 2;
  const timeX = (time) => lane.x + lane.width * time / 12;
  await page.mouse.click(timeX(5.1), laneY);
  await page.locator('.surface-tag[data-surface="wood"]').waitFor();
  assert.notEqual(await monitor.evaluate((canvas) => canvas.toDataURL()), initialFrame);
  console.log('review → footage: clicked time axis from stone to wood, exact canvas content changed');

  const cloth = page.getByRole('button', { name: '衣料 S' });
  const rack = await cloth.boundingBox();
  const x = rack.x + 27;
  const y = rack.y + rack.height / 2;
  const drag = async (distance, elapsed) => {
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.waitForTimeout(elapsed);
    await page.mouse.move(x + distance, y);
    await page.mouse.up();
    return Number((await page.locator('.touch-meter output').textContent()).replace('%', ''));
  };
  const soft = await drag(15, 110);
  const loud = await drag(105, 47);
  assert.ok(loud > soft + 20, 'drag speed changes the live Foley intensity');
  console.log('props → performance: cloth drag intensity', { soft, loud });

  const sounds = () => page.locator('.sound-mark').evaluateAll((items) => items.map((item) => item.getAttribute('aria-label')));
  const baseline = await sounds();
  assert.equal(baseline.length, 13);
  await page.mouse.move(timeX(4.15), laneY);
  await page.mouse.down();
  await page.mouse.move(timeX(6.7), laneY, { steps: 10 });
  await page.mouse.up();
  await page.getByLabel('补录选区', { exact: true }).waitFor();
  await page.getByRole('button', { name: '补录选区', exact: true }).click();
  await page.getByText('录制中', { exact: true }).waitFor();
  await page.waitForTimeout(340);
  await page.keyboard.press('a');
  await page.waitForTimeout(450);
  await page.keyboard.press('d');
  await page.getByText('补录已保存，可以切换 A / B 回听。').waitFor();
  const revised = await sounds();
  assert.equal(revised.length, 12);
  assert.ok(revised.some((label) => /^脚步 · 木板 · 4\.[45]\d 秒 · 力度 68%$/.test(label)));
  assert.ok(revised.some((label) => /^落物 · 4\.\d+ 秒 · 力度 68%$/.test(label)));
  assert.ok(revised.some((label) => label === baseline[0]));
  assert.ok(revised.includes(baseline.find((label) => label.includes('金属') && label.includes('10.52'))));
  const editedWave = await page.locator('.wave-lane canvas').first().evaluate((canvas) => canvas.toDataURL());
  const editedOffset = await page.locator('.offset strong').textContent();
  await page.getByRole('button', { name: 'A 修正前' }).click();
  assert.deepEqual(await sounds(), baseline);
  assert.notEqual(await page.locator('.wave-lane canvas').first().evaluate((canvas) => canvas.toDataURL()), editedWave);
  assert.notEqual(await page.locator('.offset strong').textContent(), editedOffset);
  const seekStart = await page.getByLabel('监看时码').textContent();
  await page.getByRole('button', { name: '试听选区' }).click();
  await page.getByText('回放中', { exact: true }).waitFor();
  assert.notEqual(await page.getByLabel('监看时码').textContent(), seekStart);
  await page.getByRole('button', { name: '停止', exact: true }).click();
  await page.getByRole('button', { name: 'B 当前' }).click();
  assert.deepEqual(await sounds(), revised);
  console.log('footage + props → performance → review: punch events keep wood sample tags and preserve outside sound marks. A/B switches marks, waveform, offset and selected audition');
  await page.screenshot({ path: path.join(logs, 'comparison.png') });

  const pending = page.waitForEvent('download', { timeout: 23_000 });
  await page.getByRole('button', { name: /导出成片/ }).click();
  const download = await pending;
  assert.equal(download.suggestedFilename(), '闭馆之后 - 录次 2.webm');
  const movie = path.join(logs, '录次02.webm');
  await download.saveAs(movie);
  const base64 = (await fs.readFile(movie)).toString('base64');
  const metadata = await page.evaluate(async (base64) => {
    const bytes = Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
    const video = document.createElement('video');
    video.src = URL.createObjectURL(new Blob([bytes], { type: 'video/webm' }));
    document.body.append(video);
    try {
      const audio = new AudioContext();
      const media = audio.createMediaElementSource(video);
      const analyzer = audio.createAnalyser();
      const sampler = new Float32Array(analyzer.fftSize);
      const canvas = document.createElement('canvas');
      canvas.width = 40;
      canvas.height = 30;
      const context = canvas.getContext('2d');
      media.connect(analyzer);
      await audio.resume();
      await video.play();
      const stream = video.captureStream();
      const signatures = [];
      const hits = [];
      for (let tick = 0; tick < 38; tick++) {
        await new Promise((resolve) => setTimeout(resolve, 60));
        analyzer.getFloatTimeDomainData(sampler);
        const energy = sampler.reduce((sum, current) => sum + current * current, 0) / sampler.length;
        if (energy > 0.00002) hits.push({ time: video.currentTime, energy });
        if (tick % 12 === 0) {
          context.drawImage(video, 0, 0, 40, 30);
          signatures.push(canvas.toDataURL());
        }
      }
      const result = { width: video.videoWidth, height: video.videoHeight, videoTracks: stream.getVideoTracks().length, audioTracks: stream.getAudioTracks().length, uniqueFrames: new Set(signatures).size, hits };
      video.pause();
      await audio.close();
      return result;
    } finally {
      URL.revokeObjectURL(video.src);
      video.remove();
    }
  }, base64);
  assert.equal(metadata.width, 960);
  assert.equal(metadata.height, 540);
  assert.equal(metadata.videoTracks, 1);
  assert.equal(metadata.audioTracks, 1);
  assert.ok(metadata.uniqueFrames >= 3);
  assert.ok(metadata.hits.some(({ time }) => time >= 0.8 && time < 1.08));
  console.log('review + footage → delivery: downloaded selected take B, replay decodes moving 960×540 picture and audible timed PCM', { bytes: (await fs.stat(movie)).size, ...metadata, hits: metadata.hits.length });

  const mobile = await browser.newPage({ viewport: { width: 375, height: 860 }, isMobile: true, hasTouch: true });
  await mobile.goto(url);
  await mobile.getByRole('heading', { name: '《闭馆之后》' }).waitFor();
  await mobile.screenshot({ path: path.join(logs, 'mobile.png'), fullPage: true });
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth), 375);
  console.log('375px mobile fits viewport');
  assert.deepEqual(errors, []);
  console.log('no browser JavaScript errors');
} finally {
  await browser.close();
}
