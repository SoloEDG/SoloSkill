import type {Folio,Offset} from '../../../shared/document';

export function alignmentError(folio:Folio,offset:Offset) {
  const dx = folio.originalShift.x + offset.x;
  const dy = folio.originalShift.y + offset.y;
  return Math.hypot(dx,dy);
}

export function alignmentLabel(error:number) {
  if (error < 1.5) return '参考十字已重合';
  if (error < 4) return '仍有细小错位';
  return '请让两组参考十字重合';
}
