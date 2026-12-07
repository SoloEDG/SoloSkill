export interface Replay {
  scope: 'section' | 'full';
  first: number;
  last: number;
  woven: number;
  running: boolean;
}

export function startReplay(row: number, length: number, running: boolean, scope: Replay['scope'] = 'section'): Replay {
  const first = scope === 'full' ? 0 : Math.max(0, row - 2);
  const last = scope === 'full' ? length - 1 : Math.min(length - 1, row + 3);
  return { scope, first, last, woven: first - 1, running };
}

export function advanceReplay(replay: Replay): Replay {
  const woven = Math.min(replay.last, replay.woven + 1);
  return { ...replay, woven, running: replay.running && woven < replay.last };
}
