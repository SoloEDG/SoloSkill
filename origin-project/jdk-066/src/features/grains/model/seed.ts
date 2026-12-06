import type { Grain } from '../../../shared/types';
export function seedGrains(level:number):Grain[] {
  const grains:Grain[]=[];
  for(let y=2;y<9;y++)for(let i=0;i<6;i++) {
    const offset=level===2?1:0;
    grains.push({id:grains.length,x:12+i,y,color:offset?'blue':'coral'});
    grains.push({id:grains.length,x:26+i,y,color:offset?'coral':'blue'});
  }
  return grains;
}
