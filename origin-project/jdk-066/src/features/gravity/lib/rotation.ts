import { turns } from '../../../shared/grid';
import type { Direction } from '../../../shared/types';

export function rotate(current: Direction, turn: number): Direction {
  const index = turns.indexOf(current);
  const next = (index + turn + turns.length) % turns.length;
  return turns[next];
}
export const arrows: Record<Direction, string> = {
  down: '↓', left: '←', up: '↑', right: '→',
};
export const directionName: Record<Direction, string> = {
  down: '向下', left: '向左', up: '向上', right: '向右',
};
