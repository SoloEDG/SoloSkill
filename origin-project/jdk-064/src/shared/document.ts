export type Band = 'visible' | 'infrared' | 'ultraviolet';
export type Point = {x:number;y:number};
export type Rect = Point & {width:number;height:number};
export type Offset = Point;
export type Folio = {
  id:string; title:string; subtitle:string; visibleLines:string[];
  symbol:string; hiddenBand:Band; target:Rect; originalShift:Offset; companion:string;
};
export type Mark = {id:string;folio:string;symbol:string;rect:Rect;band:Band;offset:Offset;created:number};
export type Setting = {band:Band;offset:Offset;mix:number;region:Rect|null};
export type Reading = Mark & {valid:boolean;reason:string};
export const SHEET={width:840,height:560};
export const SYMBOLS=['潮','灯','归'] as const;
