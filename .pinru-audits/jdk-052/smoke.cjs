const assert = require('node:assert/strict');
const { readFile } = require('node:fs/promises');
const { chromium } = require('/tmp/jdk052-browser/node_modules/playwright-core');
const { PNG } = require('/tmp/jdk052-browser/node_modules/pngjs');
const { join } = require('node:path');

const url = process.argv[2] ?? 'http://127.0.0.1:8052';
const artifact = file => join(__dirname, 'logs', file);

function measure(buffer, color) {
  const image = PNG.sync.read(buffer);
  let pixels = 0;
  let minY = image.height;
  let maxY = 0;
  for (let y = 45; y < image.height - 35; y++) {
    for (let x = 0; x < image.width; x++) {
      const i = (y * image.width + x) * 4;
      if (color.every((component, index) => Math.abs(image.data[i + index] - component) <= 14)) {
        pixels++;
        minY = Math.min(minY, y);
        maxY = Math.max(maxY, y);
      }
    }
  }
  return { pixels, minY, maxY, height: image.height };
}

(async () => {
  const browser = await chromium.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1480, height: 900 }, acceptDownloads: true });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    page.on('response', response => { if (response.status() >= 400) errors.push(response.status() + ' ' + response.url()); });
    assert.equal((await page.goto(url)).status(), 200);
    await page.locator('.scene canvas').last().waitFor();
    await page.screenshot({ path: artifact('desktop.png'), fullPage: true });
    const raw = page.locator('.rig-a canvas');
    const result = page.locator('.rig-b canvas');
    const stats = async () => [measure(await raw.screenshot(), [240, 163, 143]), measure(await result.screenshot(), [165, 233, 212])];
    for (const metric of await stats()) assert.ok(metric.pixels > 250 && metric.minY > 25 && metric.maxY < metric.height - 25, JSON.stringify(metric));
    const output = async name => (await page.getByLabel(name, { exact: true }).textContent()).trim();
    const fix = page.getByRole('button', { name: '应用区间修整' });
    const flag = (name, f) => page.getByRole('button', { name: new RegExp(name + '.*F' + f) }).first();
    const download = async button => {
      const [file] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: button, exact: true }).click()]);
      return JSON.parse(await readFile(await file.path(), 'utf8'));
    };
    const source = await download('导出 JSON');
    console.log('首页与画面', url, await stats(), '初始异常', await page.locator('.flag-list').innerText());
    await flag('关节跳动', '047').click();
    assert.match(await page.locator('.scope').innerText(), /左腕[\s\S]*F47 – F48/u);
    assert.equal(await page.getByRole('slider', { name: '播放帧' }).inputValue(), '47');
    const wrist = await output('原始坐标');
    assert.equal(wrist, await output('修整坐标'));
    await fix.click();
    assert.notEqual(wrist, await output('修整坐标'));
    assert.match(await page.locator('.diff').innerText(), /[1-9]\d*\.\d cm/u);
    assert.equal(wrist, await output('原始坐标'));
    assert.equal(await page.locator('.flag.spike[aria-pressed=true] .lucide-check').count(), 1);
    console.log('异常 → 修整 → 对比 / 左腕双采样尖峰寻址 F47–48，修后原始坐标保留，结果改变，异常标为已处理。');

    await flag('脚底滑动', '072').click();
    assert.equal(await page.getByLabel('修整方式').inputValue(), 'lock');
    await fix.click();
    const foot = await download('导出选区');
    assert.equal(foot.frames.length, 9);
    assert.ok(foot.frames.every(pose => pose.foot_r[0] === foot.frames[0].foot_r[0] && pose.foot_r[2] === foot.frames[0].foot_r[2]));
    console.log('脚底滑动 → 区间锁定 → 选区导出 / F72–80 共 9 帧，脚底 X/Z 恒定。');

    await flag('短暂缺测', '109').click();
    assert.equal(await output('原始坐标'), '缺测');
    assert.equal(await output('修整坐标'), '缺测');
    await fix.click();
    assert.notEqual(await output('修整坐标'), '缺测');
    await page.getByRole('button', { name: '撤销' }).click();
    assert.equal(await output('修整坐标'), '缺测');
    await page.getByRole('button', { name: '重做' }).click();
    assert.notEqual(await output('修整坐标'), '缺测');
    console.log('缺测 → 插值 → 对比 / 左列缺测保留，右列补点，撤销与重做恢复相应状态。');

    await page.getByRole('button', { name: '骨盆', exact: true }).click();
    await page.getByLabel('X 轴偏移 cm').fill('12');
    await page.getByRole('button', { name: '应用偏移' }).click();
    const cleaned = await download('导出 JSON');
    const dx = index => cleaned.frames[index].pelvis[0] - source.frames[index].pelvis[0];
    assert.ok(Math.abs(dx(109) - 0.12) < 1e-9 && dx(106) > 0 && dx(106) < dx(109) && dx(103) === 0 && dx(115) === 0);
    assert.notDeepEqual(cleaned.frames[47].wrist_l, source.frames[47].wrist_l);
    assert.equal(cleaned.frames[108].elbow_r[0], source.frames[108].elbow_r[0]);
    assert.ok(cleaned.frames[109].elbow_r);
    console.log('关节层级 → 关键姿态 → 完整导出 / F109 骨盆 X +12 cm，F106 位移为中间值，F103 和 F115 为零。');

    const before = await result.screenshot();
    await page.getByRole('button', { name: '播放', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('input[type=range]').value !== '109');
    await page.getByRole('button', { name: '暂停', exact: true }).click();
    assert.notDeepEqual(await result.screenshot(), before);
    await page.getByRole('button', { name: '正视', exact: true }).click();
    assert.equal(await page.getByRole('button', { name: '正视', exact: true }).getAttribute('aria-pressed'), 'true');
    for (const metric of await stats()) assert.ok(metric.pixels > 250);
    console.log('播放 → 双角色移动 / 单播放头驱动两列，暂停后的画面像素有变化；正视切换后两列仍非空白。');

    const file = page.locator('input[type=file]');
    await file.setInputFiles({ name: 'clean.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(cleaned)) });
    await page.getByText(cleaned.name, { exact: true }).waitFor();
    assert.equal(await page.getByRole('slider', { name: '播放帧' }).inputValue(), '0');
    assert.equal(await page.locator('.joint-list button').count(), 17);
    console.log('全量交付 → 骨架导回 / 导出 JSON 可还原关节和帧数，播放头回 F000。');

    for (const [id, data] of Object.entries({
      'gen-01': { format: 'proxy-surface/1', positions: [[0, 1, 2]] },
      'gen-03': { format: 'grips/1', left: [0, 1, 2], right: [1, 1, 2] },
      'gen-05': { format: 'tail-rest/1', lengths: [0.2, 0.3] },
      'gen-07': { format: 'imu/1', angularVelocity: [1, 2, 3] },
      'gen-08': { format: 'markers/1', observations: [[0, 0, 0], [1, 0, 0]] },
      'feature-01': { format: 'stage-transform/1', frame: 72, angle: 90 },
      'feature-04': { format: 'stage-landmarks/1', frame: 47, point: [1, 0, 1] },
    })) {
      await file.setInputFiles({ name: id + '.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(data)) });
      await page.getByRole('alert').waitFor();
      assert.equal(await page.getByRole('alert').innerText(), '文件规格不符');
      assert.equal(await page.getByText(cleaned.name, { exact: true }).count(), 1);
      console.log(id, '经同一导入尝试追加目标数据，规格不符，当前片段仍在；相关编辑与输出入口另查源码。');
      await file.setInputFiles({ name: 'clean.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(cleaned)) });
      await page.getByRole('alert').waitFor({ state: 'detached' });
    }
    const alternate = { ...cleaned, name: '另一骨架', joints: [{ id: 'root', name: '根', parent: null }], frames: [{ root: [0, 0, 0] }] };
    await file.setInputFiles({ name: 'alternate.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(alternate)) });
    await page.getByText('另一骨架', { exact: true }).waitFor();
    assert.equal(await page.locator('.joint-list button').count(), 1);
    assert.equal(await page.getByLabel('原始坐标').textContent(), await page.getByLabel('修整坐标').textContent());
    console.log('gen-02 / feature-02 尝试导入第二份骨架和片段，替换当前工作区，双列为它自己的 A/B；没有桥接目标或节奏映射。');
    console.log('gen-04 / gen-06 / gen-09 / gen-10 / feature-03 / feature-05 最接近流程已实查 / 骨架层级只呈现单片拓扑、导入替换片段、关键姿态为当前关节局部偏移、导出解码仍是逐帧绝对三坐标，详细源码证据见逐题记录。');
    assert.deepEqual(Object.keys(cleaned).sort(), ['format', 'fps', 'frames', 'joints', 'name']);
    assert.deepEqual(errors, []);

    const mobile = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    await mobile.goto(url);
    await mobile.locator('.scene canvas').last().waitFor();
    await mobile.screenshot({ path: artifact('mobile.png'), fullPage: true });
    const narrow = measure(await mobile.locator('.rig-b canvas').screenshot(), [165, 233, 212]);
    assert.ok(narrow.pixels > 90 && narrow.minY > 12 && narrow.maxY < narrow.height - 12, JSON.stringify(narrow));
    assert.ok(await mobile.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    console.log('窄屏像素与横向边界', narrow, '桌面及手机截图 desktop.png / mobile.png，无浏览器异常');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
