import type {Reading,Folio} from '../../../shared/document';

export function inferOrder(readings:Reading[],folios:Folio[]) {
  const valid=new Map<string,Reading>();
  for(const r of readings)if(r.valid)valid.set(r.symbol,r);
  const links=[['潮','灯'],['灯','归']].map(([from,to])=>({from,to,known:valid.has(from)&&valid.has(to)}));
  const options=permutations(folios.map(f=>f.id)).filter(sequence=>
    links.every(edge=>!edge.known||sequence.indexOf(valid.get(edge.from)!.folio)<sequence.indexOf(valid.get(edge.to)!.folio)));
  return {links,options,known:valid.size};
}
function permutations(items:string[]):string[][] {
  if(items.length===0)return [[]];
  return items.flatMap((item,i)=>permutations(items.filter((_,j)=>i!==j)).map(tail=>[item,...tail]));
}
