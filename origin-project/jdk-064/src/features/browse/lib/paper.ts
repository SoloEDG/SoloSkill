import {SHEET} from '../../../shared/document';

export function paper(ctx:CanvasRenderingContext2D,id:string) {
  const {width,height}=SHEET;
  ctx.fillStyle='#1c2b31';ctx.fillRect(0,0,width,height);
  ctx.save();
  ctx.beginPath();ctx.moveTo(70,43);ctx.lineTo(735,34);ctx.lineTo(763,83);ctx.lineTo(756,474);ctx.lineTo(712,507);
  ctx.lineTo(117,518);ctx.lineTo(75,487);ctx.lineTo(67,130);ctx.lineTo(82,116);ctx.closePath();ctx.clip();
  const gradient=ctx.createLinearGradient(60,50,760,500);gradient.addColorStop(0,'#c6ad7b');gradient.addColorStop(.5,'#dac594');gradient.addColorStop(1,'#b39666');
  ctx.fillStyle=gradient;ctx.fillRect(40,20,760,520);
  for(let i=0;i<9500;i++){
    const x=(i*953+id.charCodeAt(0)*13)%760+40,y=(i*821+i*i*3)%520+20;
    ctx.fillStyle=i%3===0?'#64503913':'#f4e2af14';ctx.fillRect(x,y,1+(i%4),1);
  }
  ctx.strokeStyle='#8b483542';ctx.lineWidth=1;
  for(let x=142;x<750;x+=73){ctx.beginPath();ctx.moveTo(x,81);ctx.lineTo(x,474);ctx.stroke();}
  ctx.strokeRect(111,81,607,393);
  ctx.strokeStyle='#5a422b24';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(110,257);ctx.bezierCurveTo(350,248,530,269,734,246);ctx.stroke();
  ctx.restore();
}
