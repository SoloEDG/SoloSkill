import type {Platform} from '../../../shared/document'
export function PlatformSettings({platform,onChange}:{platform:Platform;onChange:(key:'mass'|'friction',value:number)=>void}) {
  return <section className="platform"><h2>滑动底座</h2>
    <label><span>质量 <b>{platform.mass.toFixed(1)} kg</b></span><input type="range" min=".7" max="8" step=".1" value={platform.mass} aria-label="底座质量" onChange={e=>onChange('mass',+e.target.value)}/></label>
    <label><span>阻尼 <b>{platform.friction.toFixed(2)} N·s/m</b></span><input type="range" min=".05" max="2" step=".02" value={platform.friction} aria-label="底座阻尼" onChange={e=>onChange('friction',+e.target.value)}/></label>
  </section>
}
