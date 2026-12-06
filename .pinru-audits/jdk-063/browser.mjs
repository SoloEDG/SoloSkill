import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import { chromium } from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';
const url=process.argv[2]??'http://127.0.0.1:8063';
const home=await fetch(url),html=await home.text();assert.ok(home.ok);
const asset=html.match(/src="(\/assets\/[^"]+)"/)[1];
assert.ok((await fetch(url+asset)).ok);
assert.equal(await(await fetch(url+'/smoke/deep-link')).text(),html);
const b=await chromium.launch({channel:'chrome'});
try {
 const p=await b.newPage({viewport:{width:1440,height:1080},acceptDownloads:true});
 const errors=[];p.on('pageerror',e=>errors.push(e.message));await p.goto(url);
 await p.getByRole('heading',{name:'菌径',exact:true}).waitFor();
 const map=p.locator('canvas[aria-label^="土壤地图"]');
 async function click(x,y){const r=await map.boundingBox();await p.mouse.click(r.x+(x+.5)*r.width/20,r.y+(y+.5)*r.height/13);}
 async function step(n){for(let i=0;i<n;i++){const button=p.getByRole('button',{name:'推进一轮'});if(await button.isDisabled())break;await button.click();}}
 async function snapshot(){
   const d=p.waitForEvent('download');await p.getByRole('button',{name:'下载生存记录'}).click();
   return JSON.parse(await fs.readFile(await(await d).path(),'utf8')).colony;
 }
 await p.screenshot({path:new URL('./logs/desktop.png',import.meta.url).pathname,fullPage:true});
 await click(5,5);assert.match(await p.getByRole('status').innerText(),/每次只能/);
 await click(3,7);await click(4,7);await click(5,7);await click(6,7);
 let s=await snapshot();assert.equal(s.nodes.length,5);assert.ok(Math.abs(s.bank-10.8)<1e-7);assert.equal(s.connected.length,5);
 await step(15);s=await snapshot();assert.ok(s.budget.delivered>0);assert.ok(s.foods[0].remaining<23);assert.ok(s.bank>10.8);
 console.log('soil → growth → transport',JSON.stringify({nodes:s.nodes.length,bank:s.bank,extracted:s.budget.extracted,delivered:s.budget.delivered}));
 const core=[...s.nodes];const expected=14+s.budget.extracted;
 assert.ok(Math.abs(expected-(s.bank+core.reduce((n,x)=>n+x.stock,0)+s.budget.construction+s.budget.upkeep+s.budget.lost))<1e-7);
 await click(6,6);await click(6,5);await click(6,4);await click(7,4);await click(8,4);await click(9,4);await click(9,5);
 await p.getByRole('button',{name:'加固',exact:true}).click();await click(9,5);
 await p.getByRole('button',{name:'生长',exact:true}).click();await click(9,6);
 await step(13);s=await snapshot();
 assert.equal(s.day,28);assert.equal(s.nodes.find(n=>n.x===9&&n.y===6).health,0);assert.ok(s.nodes.find(n=>n.x===9&&n.y===5).health>.5);
 console.log('hazards → growth → connectivity',JSON.stringify(s.nodes.filter(n=>n.x===9).map(n=>({at:[n.x,n.y],thick:n.thick,health:n.health}))));
 await p.getByRole('button',{name:'加固',exact:true}).click();await click(9,6);
 s=await snapshot();assert.equal(s.nodes.find(n=>n.x===9&&n.y===6).health,1);assert.ok(s.connected.includes(s.nodes.find(n=>n.x===9&&n.y===6).id));
 await p.getByRole('button',{name:'生长',exact:true}).click();await click(9,4);
 for(const [x,y] of [[10,4],[11,4],[11,3]])await click(x,y);
 await click(6,7);
 for(const [x,y] of [[6,8],[6,9],[6,10],[7,10],[8,10],[9,10],[10,10],[11,10],[12,10],[13,10],[14,10],[15,10],[16,10]])await click(x,y);
 s=await snapshot();assert.equal(s.foods.filter(f=>s.nodes.some(n=>n.x===f.x&&n.y===f.y&&s.connected.includes(n.id))).length,3);
 await step(35);s=await snapshot();assert.equal(s.outcome,'won');assert.ok(s.budget.delivered>=25);
 assert.ok(Math.abs(14+s.budget.extracted-s.bank-s.nodes.reduce((n,x)=>n+x.stock,0)-s.budget.construction-s.budget.upkeep-s.budget.lost)<1e-7);
 console.log('three food routes → survival → downloaded record',JSON.stringify({outcome:s.outcome,day:s.day,delivered:s.budget.delivered,bank:s.bank}));
 await p.screenshot({path:new URL('./logs/completed.png',import.meta.url).pathname,fullPage:true});
 await p.getByRole('button',{name:'重新接种'}).click();
 await click(3,7);await click(4,7);await click(5,7);await click(6,7);await step(2);
 s=await snapshot();const beforeLost=s.budget.lost;assert.ok(s.nodes.find(n=>n.x===6&&n.y===7).stock>0);
 await p.getByRole('button',{name:'放弃',exact:true}).click();await click(6,7);s=await snapshot();assert.ok(s.budget.lost>beforeLost);assert.equal(s.nodes.length,4);
 console.log('pruning accounts for lost in-branch nutrients');
 await p.setViewportSize({width:375,height:800});await p.reload();await p.getByRole('heading',{name:'菌径',exact:true}).waitFor();
 assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=375));
 await p.screenshot({path:new URL('./logs/mobile.png',import.meta.url).pathname,fullPage:true});
 assert.deepEqual(errors,[]);console.log('375px mobile no overflow; app page errors 0; HTTP/static/fallback passed.');
} finally {await b.close();}
