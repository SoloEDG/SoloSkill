import type { Bin,Grain,Session } from '../../../shared/types';
import { chamberAt } from '../../container';

export function binCounts(grains:Grain[],bins:Bin[]) {
  return bins.map(bin=>{
    const inside=grains.filter(g=>chamberAt(g.x,g.y,bins)?.id===bin.id);
    return {...bin,count:inside.filter(g=>g.color===bin.color).length,foreign:inside.filter(g=>g.color!==bin.color).length};
  });
}
export function evaluate(session:Session) {
  const counts=binCounts(session.grains,session.level.bins);
  const contents=counts.every(bin=>bin.count>=bin.target&&bin.foreign===0);
  const sealed=session.gates.every(g=>!g.open);
  return {counts,contents,sealed,success:contents&&(session.level.id!==3||sealed)};
}
export function downloadSession(session:Session) {
  const url=URL.createObjectURL(new Blob([JSON.stringify(session,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='gravity-hourglass-run.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
