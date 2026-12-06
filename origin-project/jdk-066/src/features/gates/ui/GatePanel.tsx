import type { Gate } from '../../../shared/types';
export function GatePanel({gates,toggle}:{gates:Gate[];toggle:(id:string)=>void}) {
  return <section className="panel"><h2>闸门控制</h2><div className="gate-list">
    {gates.map(gate=><button key={gate.id} aria-label={gate.label+'闸门'} aria-pressed={gate.open} onClick={()=>toggle(gate.id)}><b>{gate.id}</b><span>{gate.label}</span><strong>{gate.open?'开':'关'}</strong></button>)}
  </div><small>关门会阻断双向流动。闸口有颗粒时暂不能闭合。</small></section>;
}
