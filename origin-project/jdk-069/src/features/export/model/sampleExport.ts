import type { LoomDocument, Side } from '../../../shared/document';

export const pixelsPerCrossing = 40;

export function sampleDimensions(document: LoomDocument) {
  return {
    width: document.warp.length * pixelsPerCrossing,
    height: document.picks.length * pixelsPerCrossing,
  };
}

export function sampleName(title: string, format: 'png' | 'json', side: Side) {
  const face = side === 'face' ? '正面' : '反面';
  return format === 'png' ? `${title}-${face}.png` : `${title}-提花指令.json`;
}
