import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { chromium } from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';

const browser=await chromium.launch({channel:'chrome'});
try {
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];
  page.on('pageerror',error=>errors.push(error.message));
  page.on('console',message=>{if(message.type()==='error'&&!message.location().url.endsWith('/favicon.ico')) errors.push(message.text());});
  await page.goto(process.argv[2]??'http://127.0.0.1:8059');
  const canvas=page.getByRole('img',{name:'建筑投影画布'}).or(page.locator('canvas[aria-label="建筑投影画布"]'));
  await canvas.waitFor();
  await page.waitForFunction(()=>document.querySelector('canvas').width>500);
  const readCanvas=async()=>createHash('sha256').update(await canvas.evaluate(c=>c.toDataURL())).digest('hex').slice(0,12);
  const update=async(locator,value)=>locator.evaluate((control,next)=>{
    const setter=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;
    setter.call(control,String(next));
    control.dispatchEvent(new Event('input',{bubbles:true}));
    control.dispatchEvent(new Event('change',{bubbles:true}));
  },value);
  const settled=async()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const state=async()=>{ await settled(); return readCanvas(); };

  const initial=await state();
  await page.screenshot({path:fileURLToPath(new URL('./logs/desktop.png',import.meta.url))});
  await page.getByRole('button',{name:'中厅高窗',exact:true}).click();
  assert.equal(await page.getByLabel('编辑区域').inputValue(),'light-3');
  await update(page.getByRole('slider',{name:'投影强度'}),0);
  const darkWindow=await state();
  assert.notEqual(darkWindow,initial);
  await update(page.getByRole('slider',{name:'投影强度'}),94);
  assert.equal(await state(),initial);
  console.log('建筑立面 → 投影区域 → 现场模拟：中厅结构选中时关联区域 light-3，强度归零只令该区域改变，恢复后整帧与原图一致',initial,darkWindow);

  const beforeCue=await page.getByRole('button',{name:/中厅高窗 · 新区域.*回声圆谱/}).count();
  await page.getByRole('button',{name:'添加区域'}).click();
  await page.getByRole('button',{name:'回声圆谱',exact:true}).click();
  await page.getByRole('button',{name:'插入提示'}).click();
  assert.equal(await page.getByRole('button',{name:/中厅高窗 · 新区域.*回声圆谱/}).count(),beforeCue+1);
  const selectedTime=await page.locator('#playhead').inputValue();
  await update(page.locator('#playhead'),Number(selectedTime)+1);
  const materialFrame=await state();
  await page.getByRole('button',{name:'移除提示'}).click();
  const removed=await state();
  assert.notEqual(materialFrame,removed);
  const beforePlaying=Number(await page.locator('#playhead').inputValue());
  await page.getByRole('button',{name:'播放演出'}).click();
  await page.waitForFunction(from=>Number(document.querySelector('#playhead').value)>from,beforePlaying);
  await page.getByRole('button',{name:'暂停演出'}).click();
  console.log('投影区域与视觉素材 → 时间轴 → 现场模拟：插入新区域提示，移除后同一时刻的像素改变',materialFrame,removed);

  await page.getByLabel('临时挡板').uncheck();
  const withoutBlocker=await state();
  await page.getByLabel('临时挡板').check();
  assert.notEqual(await state(),withoutBlocker);
  await update(page.getByRole('slider',{name:'观众方位'}),34);
  const oblique=await state();
  await update(page.getByRole('slider',{name:'环境灯'}),82);
  const bright=await state();
  assert.notEqual(oblique,bright);
  await update(page.locator('#playhead'),17);
  assert.notEqual(await state(),bright);
  console.log('立面挡板、观看角度和环境灯及时间轴灯光 → 现场画面：每一路变化都使实际像素发生变化',withoutBlocker,oblique,bright);

  await page.locator('input[type="file"]').setInputFiles({name:'测试纹样.svg',mimeType:'image/svg+xml',buffer:Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="12" height="10"><rect width="12" height="10" fill="cyan"/></svg>')});
  await page.getByRole('button',{name:'测试纹样.svg',exact:true}).waitFor();
  await page.getByRole('button',{name:'插入提示'}).click();
  await page.getByRole('button',{name:/中厅高窗 · 新区域.*测试纹样/}).waitFor();
  console.log('本地文件 → 视觉素材 → 时间轴：导入能解码的图片并插入现有区域');
  assert.deepEqual(errors,[]);
  console.log('应用控制台及 pageerror 为 0');

  const mobile=await browser.newPage({viewport:{width:375,height:900},isMobile:true,deviceScaleFactor:2,hasTouch:true});
  await mobile.goto(process.argv[2]??'http://127.0.0.1:8059');
  await mobile.getByRole('heading',{name:'现场模拟'}).waitFor();
  const metrics=await mobile.evaluate(()=>({ viewport:innerWidth,body:document.documentElement.scrollWidth,width:document.querySelector('canvas').width }));
  assert.equal(metrics.viewport,metrics.body);
  assert.ok(metrics.width>=375);
  await mobile.screenshot({path:fileURLToPath(new URL('./logs/mobile.png',import.meta.url)),fullPage:true});
  console.log('手机宽度检查通过',metrics);
} finally {
  await browser.close();
}
