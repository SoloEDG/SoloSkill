import type { Bin } from '../../../shared/types';

export const initialBins: Bin[] = [
  { id: 'left', label: '珊瑚仓', x: 1, y: 25, width: 21, height: 12, color: 'coral', target: 32 },
  { id: 'right', label: '蓝砂仓', x: 23, y: 25, width: 20, height: 12, color: 'blue', target: 32 },
];
export function chamberAt(x: number, y: number, bins: Bin[]) {
  return bins.find(bin => {
    const withinX = x >= bin.x && x < bin.x + bin.width;
    const withinY = y >= bin.y && y < bin.y + bin.height;
    return withinX && withinY;
  });
}
