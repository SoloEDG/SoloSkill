import type {Folio,Mark,Offset,Band,Reading} from '../../../shared/document';
import {intersection} from '../../../shared/math';

export function evaluateMark(mark:Mark,folio:Folio,offset:Offset,band:Band):Reading {
  const area=folio.target.width*folio.target.height;
  const aligned=Math.hypot(folio.originalShift.x+offset.x,folio.originalShift.y+offset.y)<1.5;
  let reason='该光谱尚不能支持此符号';
  let valid=false;
  if(mark.band===folio.hiddenBand&&band===mark.band&&aligned&&mark.symbol===folio.symbol&&intersection(mark.rect,folio.target)/area>.65) {
    valid=true;reason='波段、配准与选区支持此读法';
  }else if(mark.band!==band)reason='当前波段不同，请切回原标注的光谱核对';
  else if(!aligned)reason='配准已改变，原选区证据需要重验';
  else if(intersection(mark.rect,folio.target)/area<=.65)reason='选区没有覆盖足够的残墨';
  else if(mark.symbol!==folio.symbol)reason='该符号与框内残墨不一致';
  return {...mark,valid,reason};
}
