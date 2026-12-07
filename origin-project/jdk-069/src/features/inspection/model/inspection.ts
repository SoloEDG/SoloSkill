import type { FloatIssue, LoomDocument, Side } from '../../../shared/document';

export const limits = [2, 3, 4, 5, 6, 7, 8, 9, 10];
export const sideNames: Record<Side, string> = { face: '正面', back: '反面' };

export function changeLimit(document: LoomDocument, floatLimit: number): LoomDocument {
  return limits.includes(floatLimit) && document.floatLimit !== floatLimit ? { ...document, floatLimit } : document;
}

export function issueLabel(issue: FloatIssue): string {
  return `${sideNames[issue.side]}${issue.axis === 'warp' ? '经线' : '纬线'}浮线`;
}

export function issueLocation(issue: FloatIssue): string {
  const { end, row } = issue.start;
  if (issue.axis === 'weft') return `第 ${row + 1} 行 · ${end + 1}–${end + issue.length} 根经线`;
  return `第 ${row + 1}–${row + issue.length} 行 · 第 ${end + 1} 根经线`;
}
