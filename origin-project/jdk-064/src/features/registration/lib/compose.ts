import type {Folio,Setting} from '../../../shared/document';
import {SHEET} from '../../../shared/document';
import {paper} from '../../browse';
import {expose} from '../../spectra';

export function compose(ctx:CanvasRenderingContext2D,folio:Folio,setting:Setting) {
  const base=document.createElement('canvas');base.width=SHEET.width;base.height=SHEET.height;
  const ground=base.getContext('2d')!;paper(ground,folio.id);expose(ground,folio,'visible');
  ctx.clearRect(0,0,SHEET.width,SHEET.height);ctx.drawImage(base,0,0);
  if(setting.band==='visible')return;
  const layer=document.createElement('canvas');layer.width=SHEET.width;layer.height=SHEET.height;
  const image=layer.getContext('2d')!;paper(image,folio.id);expose(image,folio,setting.band);
  ctx.save();
  if(setting.region){const r=setting.region;ctx.beginPath();ctx.rect(r.x,r.y,r.width,r.height);ctx.clip();}
  ctx.globalAlpha=setting.region?setting.mix:.72;
  ctx.drawImage(layer,setting.offset.x,setting.offset.y);
  ctx.restore();
}
