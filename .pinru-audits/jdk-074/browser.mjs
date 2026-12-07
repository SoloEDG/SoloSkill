import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import {chromium} from '/Users/cool/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs'
const audit=new URL('./logs/',import.meta.url)
const browser=await chromium.launch({channel:'chrome'})
try {
 const page=await browser.newPage({viewport:{width:1440,height:1030},acceptDownloads:true})
 const errors=[]
 page.on('pageerror',error=>errors.push(error.message))
 const url='http://127.0.0.1:8074'
 const response=await page.goto(url)
 assert.ok(response.ok())
 const html=await response.text()
 const asset=html.match(/src="(\/assets\/[^"]+)"/)[1]
 assert.ok((await fetch(url+asset)).ok)
 assert.equal(await (await fetch(url+'/studio')).text(),html)
 const data=selector=>page.locator(selector).evaluate(canvas=>canvas.toDataURL())
 const [original,paper,reflection]=await Promise.all(['.original canvas','.paper canvas','.reflection canvas'].map(data))
 const content=await page.locator('.reflection canvas').evaluate(canvas=>{
  const pixels=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data
  let colored=0
  for(let i=0;i<pixels.length;i+=4)if(pixels[i+1]-pixels[i]>35||pixels[i]-pixels[i+1]>45)colored++
  return colored
 })
 assert.ok(content>500,'native reflection contains a real raster image')
 await page.screenshot({path:new URL('desktop.png',audit).pathname,fullPage:true})
 const box=await page.locator('.original canvas').boundingBox()
 await page.mouse.move(box.x+box.width*.25,box.y+box.height*.31)
 await page.mouse.down()
 await page.mouse.move(box.x+box.width*.77,box.y+box.height*.61,{steps:15})
 await page.mouse.up()
 await page.getByRole('button',{name:'撤笔'}).waitFor()
 assert.notEqual(await data('.original canvas'),original)
 assert.notEqual(await data('.paper canvas'),paper)
 assert.notEqual(await data('.reflection canvas'),reflection)
 await page.getByRole('button',{name:'撤笔'}).click()
 assert.equal(await data('.paper canvas'),paper)
 console.log('Pass: drawing changes source, mapped sheet and reflected Canvas pixel buffers, and undo restores the sheet.')
 await page.getByRole('button',{name:'圆锥镜',exact:true}).click()
 assert.notEqual(await data('.paper canvas'),paper)
 assert.notEqual(await data('.reflection canvas'),reflection)
 const cone=await data('.paper canvas')
 await page.getByRole('slider',{name:'左右摆位'}).fill('20')
 assert.notEqual(await data('.paper canvas'),cone)
 const offset=await data('.paper canvas')
 await page.getByRole('slider',{name:'观察高度'}).fill('300')
 assert.notEqual(await data('.paper canvas'),offset)
 await page.getByRole('button',{name:'固定纸稿 · 试换眼位'}).click()
 const locked=await data('.paper canvas'),lockedMirror=await data('.reflection canvas')
 await page.getByRole('slider',{name:'侧向角度'}).fill('22')
 assert.equal(await data('.paper canvas'),locked)
 assert.notEqual(await data('.reflection canvas'),lockedMirror)
 console.log('Pass: cylinder/cone, placement and design eye height update ray geometry, while locked-paper observation changes only the reflection.')
 await page.screenshot({path:new URL('cone.png',audit).pathname,fullPage:true})
 const pending=page.waitForEvent('download')
 await page.getByRole('button',{name:/下载打印 PNG/}).click()
 const download=await pending
 const bytes=await fs.readFile(await download.path())
 const scaleOffset=bytes.indexOf('pHYs')
 assert.ok(scaleOffset>0)
 assert.equal(bytes.readUInt32BE(scaleOffset+4),1714)
 assert.equal(bytes.readUInt32BE(scaleOffset+8),1714)
 assert.equal(bytes[scaleOffset+12],1)
 const result=await page.evaluate(async png=>{
  const image=new Image()
  image.src='data:image/png;base64,'+png
  await image.decode()
  const surface=document.createElement('canvas')
  surface.width=image.width;surface.height=image.height
  const ctx=surface.getContext('2d')
  ctx.drawImage(image,0,0)
  const downloaded=ctx.getImageData(48,48,720,720).data
  const live=document.querySelector('.paper canvas').getContext('2d').getImageData(0,0,720,720).data
  let differ=0
  for(let i=0;i<live.length;i++)if(live[i]!==downloaded[i])differ++
  const center=Math.round((20+210)*720/420)
  const mark=ctx.getImageData(48+center,48+360,1,1).data
  return {width:image.width,height:image.height,differ,center:[...mark]}
 },bytes.toString('base64'))
 assert.equal(result.width,816)
 assert.equal(result.height,816)
 assert.equal(result.differ,0)
 assert.ok(result.center[0]<210)
 await download.saveAs(new URL('print.png',audit).pathname)
 console.log('Pass: downloaded 816×816 PNG includes its physical scale and the visible print content with placement marks matches all 720×720 artwork pixels.')
 await page.setViewportSize({width:375,height:812})
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth===window.innerWidth))
 await page.screenshot({path:new URL('mobile.png',audit).pathname,fullPage:true})
 assert.deepEqual(errors,[])
 console.log('Pass: 375px viewport fits and application reports no uncaught errors.')
} finally {await browser.close()}
