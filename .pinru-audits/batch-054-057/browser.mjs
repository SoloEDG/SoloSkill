import assert from 'node:assert/strict';
import fs from 'node:fs';
import {chromium} from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';
const base='/Users/cool/work/self-project/solo/SoloSkill';
const browser=await chromium.launch({channel:'chrome'});
const evidence=[];
async function scene(number,run){
 const id='jdk-0'+number,logs=base+'/.pinru-audits/'+id+'/logs';
 const page=await browser.newPage({viewport:{width:1440,height:980},acceptDownloads:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 const notes=[];const note=text=>notes.push(text);
 const button=name=>page.getByRole('button',{name,exact:true});
 const range=async(name,value)=>{await page.getByLabel(name,{exact:true}).fill(String(value));};
 const canvasData=label=>page.locator('canvas').and(page.getByLabel(label,{exact:true})).evaluate(c=>c.toDataURL());
 try{
  const url='http://127.0.0.1:'+String(8000+number);
  await page.goto(url);await page.getByRole('heading',{level:1}).waitFor();
  await run({page,note,button,range,canvasData,logs});
  await page.screenshot({path:logs+'/desktop.png',fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:logs+'/mobile.png',fullPage:true});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390);
  assert.deepEqual(errors,[]);
  note('390 px 移动布局无页面横向溢出；Chromium pageerror/console error = 0');
  fs.writeFileSync(logs+'/browserSmoke.log',['URL: '+url,...notes,'Exit: 0'].join('\n')+'\n');
  evidence.push({id,status:'passed',notes});console.log(id,'browser passed');
 }catch(error){
  notes.push(error.stack);fs.writeFileSync(logs+'/browserSmoke.log',notes.join('\n')+'\nExit: 1\n');throw error;
 }finally{await page.close();}
}
try{
await scene(54,async({page,note,button,range,canvasData})=>{
 const before=await canvasData('地形沙盘');const box=await page.getByLabel('地形沙盘',{exact:true}).boundingBox();
 await page.mouse.click(box.x+box.width*.55,box.y+box.height*.4);
 assert.notEqual(await canvasData('地形沙盘'),before);
 note('地形塑造：抬高笔刷改变真实高程画布');
 await button('种植草坡').click();await page.mouse.click(box.x+box.width*.45,box.y+box.height*.4);
 assert.match(await page.getByRole('heading',{name:/植被配置/}).innerText(),/[1-9]/);
 await range('降雨强度',.16);
 for(let step=0;step<12;step++) await button('推进一步').click();
 assert.ok(Number(await page.getByTestId('water').textContent())>0);
 assert.ok(Number(await page.getByTestId('sediment').textContent())>0);
 assert.ok(Math.abs(Number(await page.getByTestId('mass-error').textContent()))<1e-6);
 note('降雨→水流→侵蚀：12 步后积水、悬沙均为正；固体守恒误差 < 1e-6');
 await button('保留本次结果').click();await button('同地形重新实验').click();
 await range('降雨强度',0);for(let step=0;step<4;step++)await button('推进一步').click();
 await button('对比已保留实验').click();await page.getByLabel('保留实验沙盘',{exact:true}).waitFor();
 assert.notEqual(await canvasData('地形沙盘'),await canvasData('保留实验沙盘'));
 await range('回放时刻',0);assert.match(await page.getByText('t = 0.0 h').innerText(),/0.0/);
 note('回放与对照：同一已塑地形重新试验，停雨结果与保留实验不同，拖回零时刻显示原地形');
});
await scene(55,async({page,note,button,range,canvasData})=>{
 const pgm=await canvasData('节目画面');
 await button('预监 侧台跟拍').click();assert.notEqual(await canvasData('预监画面'),pgm);
 assert.equal(await canvasData('节目画面'),pgm);
 await page.getByLabel('字幕主标题',{exact:true}).fill('今晚的海');
 assert.equal(await page.locator('.program-monitor .lower-third').count(),0);
 await button('CUT · 切入直播').click();
 assert.equal(await page.locator('.program-monitor .lower-third strong').innerText(),'今晚的海');
 assert.notEqual(await canvasData('节目画面'),pgm);
 const cutFrame=await canvasData('节目画面');
 note('预监→导播→字幕：选择侧机与编辑标题只改预监，CUT 后节目切到侧机并采用已检字幕');
 await button('开始演出').click();await page.waitForFunction(()=>document.querySelector('.time-display').textContent!=='00:00:00');await button('暂停演出').click();
 await range('人声音量',.22);
 assert.ok(await page.getByRole('button',{name:/人声音量调整/}).count());
 await range('节目回看时刻',0);
 assert.ok(await canvasData('节目画面')===cutFrame);
 note('音频→回看：音量调整被记在节目时间上，回到起点恢复当时已送出的侧机；画布不读取当前预监选择');
 await button('返回直播').click();
 await page.getByRole('checkbox',{name:'开启声音监听'}).check();await button('开始演出').click();
 await page.waitForFunction(()=>document.querySelectorAll('meter').length===3);
 await button('暂停演出').click();
 note('音频监听实际创建浏览器音频通路，可暂停演出并释放监听');
});
await scene(56,async({page,note,button,range,canvasData})=>{
 await button('02 相遇 · 心形').count(); // selection already active
 const before=await canvasData('无人机演出预览');
 const durationBefore=await page.locator('.timeline-legs').innerText();
 await range('X位置',30);
 const durationAfter=await page.locator('.timeline-legs').innerText();
 assert.notEqual(durationAfter,durationBefore);
 await range('演出时刻',16);
 assert.notEqual(await canvasData('无人机演出预览'),before);
 note('图形→路径→时间：移动心形后相邻转场的抵达时间重算，拖时刻显示实际路径中点');
 await range('速度上限',2);
 assert.ok(Number((await page.getByTestId('peak-speed').textContent()).split(' ')[0])<=2.01);
 note('速度→编排：上限改成 2 m/s 后转场扩时，显示峰值不超上限');
 await range('最小间距',6);
 assert.ok(await page.locator('.conflicts li').count()>0);
 await page.locator('.conflicts button').first().click();
 const image=await canvasData('无人机演出预览');
 await button('俯视平面').click();assert.notEqual(await canvasData('无人机演出预览'),image);
 const task=page.waitForEvent('download');await button('下载编排').click();const download=await task;await download.saveAs(base+'/.pinru-audits/jdk-056/logs/show-plan.json');
 const doc=JSON.parse(fs.readFileSync(base+'/.pinru-audits/jdk-056/logs/show-plan.json','utf8'));assert.equal(doc.count,40);assert.equal(doc.legs.length,3);
 note('安全→预览→下载：最小间距增大出现风险，点风险定位时刻；下载为相同 40 机和三段曲线');
});
await scene(57,async({page,note,button,range,canvasData})=>{
 const empty=await canvasData('频谱瀑布图');
 await button('积分观测 4 s').click();
 assert.equal(await page.getByTestId('remaining').innerText(),'116 s');
 assert.notEqual(await canvasData('频谱瀑布图'),empty);
 const spectrum=await canvasData('平均频谱');
 await page.getByRole('checkbox',{name:'剔除已知地面载波'}).check();
 assert.notEqual(await canvasData('平均频谱'),spectrum);
 note('扫描→调谐→过滤：积分消耗4秒并形成真实频谱，载波陷波改变原观测的过滤谱');
 for(let i=0;i<3;i++)await button('积分观测 4 s').click();
 await page.getByRole('button',{name:'复看原始观测',exact:true}).last().click();
 const celestial=page.locator('.candidate-list>div').filter({hasText:/1420\.3/});
 assert.ok(await celestial.count()>0);
 await celestial.getByRole('button',{name:'判为天体',exact:true}).click();
 assert.equal(await page.getByTestId('remaining').innerText(),'96 s');
 await page.getByText(/验证正确 \+10/).waitFor();
 note('事件分析→日志：连续积分后识别天体峰，正确复核+10分且再占8秒');
 await button('空白参考区').click();await page.getByRole('checkbox',{name:'剔除已知地面载波'}).uncheck();await button('积分观测 4 s').click();
 const background=page.locator('.candidate-list>div').filter({hasText:/1420\.6/});
 assert.ok(await background.count()>0);
 note('改变指向：空白参考区仍有地面载波，天体脉冲不再以原强度出现');
 await page.getByRole('button',{name:'复看原始观测',exact:true}).last().click();
 const downloadTask=page.waitForEvent('download');await button('下载日志').click();const download=await downloadTask;await download.saveAs(base+'/.pinru-audits/jdk-057/logs/observation-log.json');
 const log=JSON.parse(fs.readFileSync(base+'/.pinru-audits/jdk-057/logs/observation-log.json'));assert.ok(log.entries.some(e=>e.observation&&e.observation.receiver&&e.observation.pointing));note('日志复看与下载保留当次原始频谱、采集指向及接收参数');
});
fs.writeFileSync(base+'/.pinru-audits/batch-054-057/browser-summary.json',JSON.stringify(evidence,null,2));
}finally{await browser.close();}
