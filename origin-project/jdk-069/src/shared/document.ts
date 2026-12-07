export type Side = 'face' | 'back';

export interface Yarn {
  name: string;
  color: string;
}

export interface Pick {
  yarn: number;
  lift: boolean[];
}

export interface LoomDocument {
  title: string;
  yarns: Yarn[];
  warp: number[];
  picks: Pick[];
  floatLimit: number;
}

export interface FabricCell {
  row: number;
  end: number;
}

export interface FloatIssue {
  id: string;
  side: Side;
  axis: 'warp' | 'weft';
  start: FabricCell;
  length: number;
}
