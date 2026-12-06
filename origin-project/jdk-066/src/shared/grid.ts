import type { Cell,Direction } from './types';
export const WIDTH=44;
export const HEIGHT=38;
export const key=(p:Cell)=>p.y*WIDTH+p.x;
export const delta:Record<Direction,Cell>={down:{x:0,y:1},left:{x:-1,y:0},up:{x:0,y:-1},right:{x:1,y:0}};
export const inside=(p:Cell)=>p.x>=0&&p.x<WIDTH&&p.y>=0&&p.y<HEIGHT;
export const turns:Direction[]=['down','left','up','right'];
