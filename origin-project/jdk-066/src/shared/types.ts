export type Cell = { x:number; y:number };
export type Grain = Cell & { id:number; color:'coral'|'blue' };
export type Direction = 'down'|'left'|'up'|'right';
export type Gate = { id:string; label:string; cells:Cell[]; open:boolean };
export type Bin = { id:string; label:string; x:number; y:number; width:number; height:number; color:Grain['color']; target:number };
export type Level = { id:number; name:string; story:string; walls:Cell[]; gates:Gate[]; bins:Bin[]; grains:Grain[] };
export type Session = { level:Level; grains:Grain[]; gates:Gate[]; gravity:Direction; tick:number; moved:number; running:boolean; solved:boolean; history:{tick:number;text:string}[] };
