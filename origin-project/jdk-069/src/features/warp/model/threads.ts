import type { LoomDocument } from '../../../shared/document';
import { groundLift, warpYarn } from '../lib/ground';

export const widths = [16, 24, 32, 40];

export function resizeWarp(document: LoomDocument, size: number): LoomDocument {
  if (!widths.includes(size) || size === document.warp.length) return document;
  return {
    ...document,
    warp: Array.from({ length: size }, (_, end) => document.warp[end] ?? warpYarn(end, size)),
    picks: document.picks.map((pick, row) => ({
      ...pick,
      lift: Array.from({ length: size }, (_, end) => pick.lift[end] ?? groundLift(row, end)),
    })),
  };
}

export function dyeEnd(document: LoomDocument, end: number, yarn: number): LoomDocument {
  if (!document.yarns[yarn] || !Number.isInteger(end) || end < 0 || end >= document.warp.length || document.warp[end] === yarn) return document;
  return {
    ...document,
    warp: document.warp.map((current, index) => index === end ? yarn : current),
  };
}
