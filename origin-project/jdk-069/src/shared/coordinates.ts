import type { FabricCell, Side } from './document';

export function screenEnd(end: number, width: number, side: Side): number {
  return side === 'face' ? end : width - end - 1;
}

export function boundCell(cell: FabricCell, rows: number, ends: number): FabricCell {
  return {
    row: Math.max(0, Math.min(rows - 1, cell.row)),
    end: Math.max(0, Math.min(ends - 1, cell.end)),
  };
}
