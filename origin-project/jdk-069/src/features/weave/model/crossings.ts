import type { FabricCell, LoomDocument, Side } from '../../../shared/document';

export function warpOnTop(document: LoomDocument, cell: FabricCell, side: Side): boolean {
  const lifted = document.picks[cell.row].lift[cell.end];
  return side === 'face' ? lifted : !lifted;
}

export function threadAt(document: LoomDocument, cell: FabricCell, side: Side) {
  const warp = warpOnTop(document, cell, side);
  const yarn = warp ? document.warp[cell.end] : document.picks[cell.row].yarn;
  return { warp, color: document.yarns[yarn].color };
}
