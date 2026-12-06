import type { Direction,Grain,Cell } from '../../../shared/types';
import { delta,inside,key } from '../../../shared/grid';

export function transport(grains:Grain[],solid:Set<number>,gravity:Direction,tick:number) {
  const d=delta[gravity],side={x:d.y,y:-d.x};
  const occupied=new Set(grains.map(key));
  const sorted=[...grains].sort((a,b)=>{
    const ahead=(b.x-a.x)*d.x+(b.y-a.y)*d.y;
    return ahead||((a.id+tick)%grains.length-(b.id+tick)%grains.length);
  });
  let moved=0;
  const next=sorted.map(grain=>{
    const parity=(grain.id+tick)%2?1:-1;
    const options=[d,{x:d.x+side.x*parity,y:d.y+side.y*parity},{x:d.x-side.x*parity,y:d.y-side.y*parity}];
    for(const move of options) {
      const p:Cell={x:grain.x+move.x,y:grain.y+move.y};
      const beside={x:grain.x+move.x-d.x,y:grain.y+move.y-d.y};
      if(move!==d && solid.has(key(beside)))continue;
      if(!inside(p)||solid.has(key(p))||occupied.has(key(p)))continue;
      occupied.delete(key(grain));occupied.add(key(p));moved++;
      return {...grain,...p};
    }
    return grain;
  });
  return {grains:next.sort((a,b)=>a.id-b.id),moved};
}
