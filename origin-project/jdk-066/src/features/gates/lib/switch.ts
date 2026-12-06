import type { Gate,Grain } from '../../../shared/types';
import { key } from '../../../shared/grid';
export function switchGate(gates:Gate[],id:string,grains:Grain[]) {
  const gate=gates.find(g=>g.id===id);
  if(!gate)return {gates,notice:'未找到闸门'};
  const occupants=new Set(grains.map(key));
  if(gate.open&&gate.cells.some(p=>occupants.has(key(p))))return {gates,notice:gate.label+'正有颗粒通过，暂停后推进一拍再关闭。'};
  const next=gates.map(g=>g.id===id?{...g,open:!g.open}:g);
  return {gates:next,notice:gate.label+(gate.open?'已关闭':'已打开')};
}
export function gateSolids(gates:Gate[]) {
  return gates.filter(g=>!g.open).flatMap(g=>g.cells);
}
