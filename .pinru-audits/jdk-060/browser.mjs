import { chromium } from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';

const port = process.argv[2] ?? 'http://127.0.0.1:8060';
const artifact = name => fileURLToPath(new URL('logs/' + name, import.meta.url));
const browser = await chromium.launch({ channel: 'chrome' });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const page = await context.newPage();
const errors = [];
page.on('pageerror', error => errors.push(error.message));
page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
const check = (description, actual) => console.log(description + ' -> ' + actual);
const button = (name) => page.getByRole('button', { name, exact: typeof name === 'string' });
const proof = async () => (await page.locator('.mark b').allTextContents()).join('');
const status = () => page.locator('.receipt').innerText();
async function place(glyph, slot) {
  await button('取字「' + glyph + '」').click();
  await button(new RegExp(`版位 0${slot}，空格`)).click();
}
async function compose(leftToRight) {
  for (const [index, glyph] of [...leftToRight].entries()) await place(glyph, index + 1);
}
async function printAndVerify() {
  await button('拉杆压印').click();
  await button('提交验印').click();
}
try {
  await page.goto(port);
  await page.getByRole('heading', { name: '听雨开门' }).waitFor();
  await page.screenshot({ path: artifact('desktop.png'), fullPage: true });
  assert(await button('取字「门」').isDisabled());
  assert(await button(/门后见月/).isDisabled());
  await place('落', 3);
  await place('雨', 4);
  assert(await button('取字「雨」').isDisabled());
  assert.equal(await page.locator('.bin .panel-head span').textContent(), '8 / 12 可用');
  check('库存 → 版位，取雨落后实物占用且可用数由十枚变八枚', '字箱锁定已入版字块');
  await button(/版位 03/).click();
  await button('左移字块').click();
  await button('拉杆压印').click();
  assert.equal(await proof(), '雨开落门');
  await button('提交验印').click();
  assert.match(await status(), /第 2 字/);
  await button('右移字块').click();
  assert(await button('提交验印').isDisabled());
  await button(/版位 02/).click();
  await button('转 90°').click();
  await printAndVerify();
  assert.equal(await proof(), '雨落开门');
  assert.match(await status(), /字向不正/);
  assert(await page.locator('.mark b').nth(2).evaluate(n => n.style.transform === 'rotate(270deg)'));
  for (let i = 0; i < 3; i++) await button('转 90°').click();
  check('版位 → 纸样，移动影响反序，转向照实进入样张，旧样张变更后不可验', '纸面雨开落门和倒转标记均实测');
  const pressure = page.getByRole('slider', { name: '印压力度' });
  await pressure.focus();
  await pressure.press('Home');
  await printAndVerify();
  assert.match(await status(), /墨迹太浅/);
  assert(await button(/门后见月/).isDisabled());
  await pressure.press('End');
  await printAndVerify();
  assert.match(await status(), /洇开/);
  await pressure.press('Home');
  for (let i = 0; i < 6; i++) await pressure.press('PageUp');
  assert.equal(await pressure.inputValue(), '60');
  await button('朱砂墨').click();
  await printAndVerify();
  assert.match(await status(), /木门的横闩抬起/);
  assert.equal(await page.locator('.progress .panel-head span').textContent(), '1 / 3 已开启');
  assert(await button(/门后见月/).isDisabled());
  await button('拆版').click();
  assert(await button('取字「门」').isEnabled());
  assert(await button(/门后见月/).isEnabled());
  check('压印 → 线索 → 进度，浅印和洇印均拒绝，正确样张解锁，拆版后才能换关', '压力 60 的朱砂实印通过且门字回箱');
  await button(/门后见月/).click();
  await compose('月见开门');
  await printAndVerify();
  assert.equal(await proof(), '门开见月');
  assert.match(await status(), /映出月光/);
  await button('拆版').click();
  await button(/山河照影/).click();
  await compose('河山照月');
  await printAndVerify();
  assert.equal(await proof(), '月照山河');
  assert.match(await status(), /册匣解开/);
  assert.equal(await page.locator('.progress .panel-head span').textContent(), '3 / 3 已开启');
  await page.getByRole('button', { name: '查看过关样张', exact: true }).first().click();
  assert.equal(await proof(), '雨落开门');
  assert.match(await page.locator('.press .panel-head').innerText(), /馆藏样张/);
  await page.screenshot({ path: artifact('completed.png'), fullPage: true });
  await page.reload();
  assert.equal(await page.locator('.progress .panel-head span').textContent(), '3 / 3 已开启');
  await page.getByRole('button', { name: '查看过关样张', exact: true }).nth(1).click();
  assert.equal(await proof(), '门开见月');
  check('进度 → 样张 → 字箱，下一关复用同一块门字并完成三关，刷新后馆藏可查', '实测三关和收藏样张完整');
  const mobile = await browser.newPage({ viewport: { width: 375, height: 900 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  await mobile.goto(port);
  await mobile.getByRole('heading', { name: '听雨开门' }).waitFor();
  assert(await mobile.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await mobile.screenshot({ path: artifact('mobile.png'), fullPage: true });
  await mobile.close();
  check('375px 可用且无横向溢出', 'mobile.png');
  assert.deepEqual(errors, []);
  check('控制台和运行错误', '0');
  console.log('Exit: 0');
} finally {
  await browser.close();
}
