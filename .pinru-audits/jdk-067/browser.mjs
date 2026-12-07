import assert from 'node:assert/strict';
import { chromium } from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';

const url = 'http://127.0.0.1:8067';
const browser = await chromium.launch({ channel: 'chrome' });
const logs = new URL('./logs/', import.meta.url);
const write = message => console.log(message);
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1020 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.clock.install();
  const response = await page.goto(url);
  assert.ok(response.ok());
  const html = await response.text();
  const asset = html.match(/src="(\/assets\/[^"]+)"/)[1];
  assert.ok((await fetch(url + asset)).ok);
  assert.equal(await (await fetch(url + '/deep-link')).text(), html);
  await page.getByRole('heading', { name: '回声接力' }).waitFor();
  await page.screenshot({ path: new URL('desktop.png', logs).pathname });

  const button = name => page.getByRole('button', { name, exact: true });
  const advance = ticks => page.clock.runFor(ticks * 250);
  const tile = (x, y) => page.locator(`[data-tile="${x}:${y}"]`).click();
  const text = async (id, expected) => assert.equal(await page.getByTestId(id).textContent(), expected);
  const position = async (id, x, y) => {
    const actor = page.getByTestId('actor-' + id);
    assert.equal(Number(await actor.getAttribute('data-x')), x);
    assert.equal(Number(await actor.getAttribute('data-y')), y);
    const cell = await page.locator(`[data-tile="${x}:${y}"]`).boundingBox();
    const marker = await actor.boundingBox();
    assert.ok(Math.abs(cell.y - marker.y) < 1 && Math.abs(cell.x - marker.x) < cell.width / 2);
  };

  await button('开始第 1 轮').click();
  await text('clock', '15.00 S');
  await button('暂停').click();
  await advance(20);
  await text('clock', '15.00 S');
  await button('继续').click();
  await tile(2, 2);
  await advance(3);
  await position(1, 2, 2);
  await text('gate-A', '已开启');
  await text('gate-B', '已关闭');
  await page.keyboard.press('e');
  await advance(1);
  await text('beacon-status', '当前角色持有');
  await button('原地等待至本轮结束').click();
  await text('clock', '0.00 S');
  write('场景 → 机关 → 录制：到达踏板 A 仅开启对应闸门，E 实际拾取信标，暂停期间步数保持，余下空步保存至 15 秒。');

  await button('开始第 2 轮').click();
  await position(1, 1, 4);
  await position(2, 1, 4);
  await text('gate-A', '已关闭');
  await tile(2, 3);
  await advance(4);
  await position(1, 2, 2);
  await position(2, 2, 3);
  await text('beacon-status', '分身 1 持有');
  await page.keyboard.press('e');
  await advance(1);
  await text('handoff-count', '1 / 2');
  await tile(2, 6);
  await advance(3);
  await position(2, 2, 6);
  await text('gate-B', '已开启');
  await button('原地等待至本轮结束').click();
  write('录制 → 分身 → 机关：第 2 轮起始位置、开门和信标复位，分身 1 原样到达 A 并拾取，玩家接过后停在 B。');

  await button('开始第 3 轮').click();
  await tile(11, 4);
  await page.getByText('路线受阻。请等分身开启闸门。').waitFor();
  await tile(2, 5);
  await advance(8);
  await position(3, 2, 5);
  await text('gate-A', '已开启');
  await text('gate-B', '已开启');
  await text('beacon-status', '分身 2 持有');
  await page.keyboard.press('e');
  await advance(1);
  await text('handoff-count', '2 / 2');
  await tile(11, 4);
  await advance(10);
  await position(3, 11, 4);
  await text('result', '通关成功');
  await button('原地等待至本轮结束').click();
  await text('result', '通关成功');
  await page.screenshot({ path: new URL('success.png', logs).pathname });
  write('分身 → 机关 → 通关：两门开启前路线被挡住，交接两次且玩家携信标到达 (11,4) 时通关。');

  async function startReplacement() {
    await button('1 分身 1').click();
    await page.getByLabel('开始步').fill('3');
    await page.getByLabel('结束步').fill('4');
    await button('重录该段').click();
    await page.getByText('正在重录选段。').waitFor();
  }
  await startReplacement();
  await button('原地等待至选段结束').click();
  await text('result', '待完成');
  assert.match(await page.getByTestId('deviation-2').textContent(), /1\.25 秒.*从分身 1 接到信标.*回放没有接到信标/);
  assert.match(await page.getByTestId('deviation-3').textContent(), /2\.25 秒.*从分身 2 接到信标.*回放没有接到信标/);
  await page.getByTestId('deviation-2').getByRole('button').click();
  assert.equal(await page.getByLabel('回放位置').inputValue(), '5');
  await page.screenshot({ path: new URL('divergence.png', logs).pathname });
  await startReplacement();
  await page.keyboard.press('e');
  await advance(1);
  await text('result', '通关成功');
  await page.getByText('暂无偏差').waitFor();
  write('选段重录 → 后续分身 → 判定：以等待替换第 1 轮步骤 [3,4) 后，首个失配分别落在 1.25 秒及 2.25 秒，结局撤回。点失配可跳到该步，补录交互后恢复双交接与成功。');

  const mobile = await browser.newPage({ viewport: { width: 375, height: 845 }, isMobile: true, deviceScaleFactor: 1 });
  mobile.on('pageerror', error => errors.push(error.message));
  await mobile.goto(url);
  await mobile.getByRole('heading', { name: '双门中继站' }).waitFor();
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth), 375);
  await mobile.screenshot({ path: new URL('mobile.png', logs).pathname, fullPage: true });
  assert.deepEqual(errors, []);
  write('375px 触屏布局无横向溢出，应用无页面异常。');
} finally {
  await browser.close();
}
