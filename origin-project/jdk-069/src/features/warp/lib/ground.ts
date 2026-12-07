export function groundLift(row: number, end: number): boolean {
  return (row + end) % 2 === 0;
}

export function warpYarn(end: number, width: number): number {
  const edge = Math.min(end, width - end - 1);
  if (edge === 1 || edge === 3) return 2;
  return edge === 2 ? 3 : 0;
}
