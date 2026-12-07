import type { FabricCell, FloatIssue, LoomDocument, Side } from '../../../shared/document';
import { warpOnTop } from '../../weave';

function scan(
  document: LoomDocument,
  side: Side,
  axis: FloatIssue['axis'],
  line: number,
  size: number,
): FloatIssue[] {
  const issues: FloatIssue[] = [];
  let start = -1;
  const locate = (index: number): FabricCell => axis === 'warp' ? { row: index, end: line } : { row: line, end: index };
  for (let index = 0; index <= size; index++) {
    const onTop = index < size && warpOnTop(document, locate(index), side) === (axis === 'warp');
    if (onTop && start < 0) start = index;
    if (onTop || start < 0) continue;
    const length = index - start;
    if (length > document.floatLimit) {
      issues.push({ id: `${side}-${axis}-${line}-${start}`, side, axis, start: locate(start), length });
    }
    start = -1;
  }
  return issues;
}

export function findFloats(document: LoomDocument): FloatIssue[] {
  const issues: FloatIssue[] = [];
  const sides: Side[] = ['face', 'back'];
  for (const side of sides) {
    document.warp.forEach((_, end) => issues.push(...scan(document, side, 'warp', end, document.picks.length)));
    document.picks.forEach((_, row) => issues.push(...scan(document, side, 'weft', row, document.warp.length)));
  }
  return issues.sort((a, b) => b.length - a.length || a.start.row - b.start.row || a.start.end - b.start.end);
}
