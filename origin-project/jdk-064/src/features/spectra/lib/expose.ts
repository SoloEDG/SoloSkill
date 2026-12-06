import type {Folio,Band} from '../../../shared/document';
import {SHEET} from '../../../shared/document';

export function expose(ctx:CanvasRenderingContext2D,folio:Folio,band:Band) {
  const shifted=band!=='visible';
  ctx.save();
  if(shifted)ctx.translate(folio.originalShift.x,folio.originalShift.y);
  ctx.font='24px "STKaiti", "KaiTi", serif';ctx.fillStyle=band==='visible'?'#3b3026b0':'#443f35a0';
  folio.visibleLines.forEach((line,i)=>ctx.fillText(line,156,156+i*62));
  ctx.strokeStyle='#533e28a0';ctx.lineWidth=2;
  for(const y of [107,445]){ctx.beginPath();ctx.moveTo(131,y);ctx.lineTo(151,y);ctx.moveTo(141,y-10);ctx.lineTo(141,y+10);ctx.stroke();}
  if(band===folio.hiddenBand) {
    ctx.font='78px "STKaiti", "KaiTi", serif';ctx.fillStyle=band==='infrared'?'#212529':'#303651';
    ctx.fillText(folio.symbol,folio.target.x+7,folio.target.y+78);
    ctx.font='19px "STKaiti", "KaiTi", serif';ctx.fillText(folio.companion,folio.target.x-98,folio.target.y+124);
  } else {
    ctx.fillStyle=band==='visible'?'#7b624c83':'#7c6c5b2e';
    ctx.fillRect(folio.target.x-9,folio.target.y+15,128,66);
    ctx.strokeStyle='#7f695333';ctx.lineWidth=8;ctx.beginPath();ctx.moveTo(folio.target.x-20,folio.target.y+25);ctx.lineTo(folio.target.x+110,folio.target.y+63);ctx.stroke();
  }
  ctx.restore();
  if(band==='ultraviolet'){ctx.fillStyle='#443b752c';ctx.fillRect(0,0,SHEET.width,SHEET.height);}
}
