import type {Pose,Turnstile} from '../../../shared/document'
export function blocked(gates:Turnstile[],from:Pose,to:Pose,delivered:string[]) {
  const gate=gates.find(g=>
    ((g.from===from.column&&g.to===to.column)||(g.to===from.column&&g.from===to.column)))
  if(!gate) return ''
  if(from.lane!==gate.lane||to.lane!==gate.lane) return gate.name+' · 请走标记车道'
  if(gate.from!==from.column||from.facing!==gate.facing) return gate.name+' · 需沿标定方向穿过'
  if(gate.key&&!delivered.includes(gate.key)) return gate.name+' · 需先投递 '+gate.key
  return ''
}
