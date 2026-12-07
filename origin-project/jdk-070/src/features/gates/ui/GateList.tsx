import type {Turnstile} from '../../../shared/document'
import {gateStatus} from '../model/status'
export function GateList({gates,delivered}:{gates:Turnstile[];delivered:string[]}) {
  return <section className="gateList"><h2>单向风闸</h2>{gates.map(g=><p key={g.id}><span>{g.name}</span><small>{String(g.from+1).padStart(2,'0')} → {String(g.to+1).padStart(2,'0')} · {['外侧','中央','内侧'][g.lane+1]} · {gateStatus(g,delivered)}</small></p>)}</section>
}
