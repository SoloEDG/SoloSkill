import type { FabricCell, FloatIssue, Side } from '../../../shared/document';
import { screenEnd } from '../../../shared/coordinates';
import type { Replay } from '../model/replay';

export function drawOverlay(
  context: CanvasRenderingContext2D,
  active: FabricCell,
  issues: FloatIssue[],
  side: Side,
  ends: number,
  unit: number,
  replay: Replay | null,
) {
  const width = ends * unit;
  context.clearRect(0, 0, context.canvas.width, context.canvas.height);
  if (replay && replay.woven < replay.last) {
    context.fillStyle = '#252b27cc';
    const hidden = replay.woven + 1;
    context.fillRect(0, hidden * unit, width, (replay.last - hidden + 1) * unit);
    context.fillStyle = '#f2bc64';
    context.fillRect(0, hidden * unit, width, Math.max(2, unit * 0.13));
  }

  context.fillStyle = '#fbe7a416';
  context.fillRect(0, active.row * unit, width, unit);
  context.strokeStyle = '#fbe7a4d9';
  context.lineWidth = Math.max(1.2, unit * 0.075);
  context.strokeRect(screenEnd(active.end, ends, side) * unit + 2, active.row * unit + 2, unit - 4, unit - 4);
  context.strokeStyle = '#ffd873';
  context.setLineDash([unit * 0.22, unit * 0.12]);
  for (const issue of issues) {
    if (issue.side !== side) continue;
    const { row, end } = issue.start;
    const lastEnd = end + (issue.axis === 'weft' ? issue.length - 1 : 0);
    const left = Math.min(screenEnd(end, ends, side), screenEnd(lastEnd, ends, side));
    const wide = issue.axis === 'weft' ? issue.length : 1;
    const tall = issue.axis === 'warp' ? issue.length : 1;
    context.strokeRect(left * unit + 2, row * unit + 2, wide * unit - 4, tall * unit - 4);
  }
  context.setLineDash([]);
}
