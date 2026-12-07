import type { LoomDocument } from '../../../shared/document';
import { groundLift, warpYarn } from '../lib/ground';

const ends = 32;
const rows = 24;

function sampleLift(row: number, end: number): boolean {
  const edge = Math.min(end, ends - end - 1);
  if (edge < 4 || row < 2 || row > rows - 3) return groundLift(row, end);
  if (row === 11 && end >= 13 && end <= 19) return true;

  const dx = Math.abs((end - 4) % 12 - 5.5);
  const dy = Math.abs(row - 11.5);
  const radius = dx + dy * 0.72;
  const ring = Math.floor(radius * 1.2);
  if (radius > 7.3) return (row + end) % 4 !== 0;
  if (ring === 5 || ring === 7) return (end + row) % 4 === 0;
  if (ring === 2 || ring === 3) return (end + row) % 4 >= 2;
  return groundLift(row, end);
}

export function initialDocument(): LoomDocument {
  return {
    title: '双菱花织样',
    yarns: [
      { name: '松烟绿', color: '#204d42' },
      { name: '本麻白', color: '#e8d5a7' },
      { name: '焦铜棕', color: '#b5623b' },
      { name: '稻穗金', color: '#d6a85a' },
    ],
    warp: Array.from({ length: ends }, (_, end) => warpYarn(end, ends)),
    picks: Array.from({ length: rows }, (_, row) => ({
      yarn: row === 1 || row === rows - 2 ? 2 : row % 8 === 3 || row % 8 === 4 ? 3 : 1,
      lift: Array.from({ length: ends }, (_, end) => sampleLift(row, end)),
    })),
    floatLimit: 6,
  };
}
