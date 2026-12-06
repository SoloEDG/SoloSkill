import type { Cell } from '../../../shared/types';
import { WIDTH,HEIGHT,key } from '../../../shared/grid';

export function containerWalls():Cell[] {
  const walls:Cell[]=[];
  for(let x=0;x<WIDTH;x++)walls.push({x,y:0},{x,y:HEIGHT-1});
  for(let y=1;y<HEIGHT-1;y++)walls.push({x:0,y},{x:WIDTH-1,y});
  for(let x=1;x<WIDTH-1;x++)if(x!==12&&x!==13&&x!==30&&x!==31)walls.push({x,y:18});
  for(let x=14;x<=21;x++) {
    const top=18-(x-14);
    for(let y=top;y<18;y++)walls.push({x,y});
  }
  for(let x=23;x<30;x++) {
    const top=18-(29-x);
    for(let y=top;y<18;y++)walls.push({x,y});
  }
  for(let y=19;y<HEIGHT-1;y++)walls.push({x:22,y});
  for(let i=0;i<7;i++) {
    walls.push({x:4+i,y:6+i},{x:39-i,y:6+i});
  }
  return [...new Map(walls.map(p=>[key(p),p])).values()];
}
export function visibleWalls(walls:Cell[]) {
  return new Set(walls.map(key));
}
