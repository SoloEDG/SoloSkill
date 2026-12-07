import type {Environment} from '../../../shared/document'
import {habit,presets} from '../model/habits'
export function EnvironmentPanel({value,change}:{value:Environment;change:(value:Environment)=>void}) {
  return <section className="environment"><div className="sectionHead"><h2>温湿度环境</h2><span>{habit(value.temperature)}</span></div>
    <div className="presets">{presets.map(p=><button key={p.name} onClick={()=>change(p.environment)}>{p.name}</button>)}</div>
    <label>温度<b>{value.temperature} °C</b><input aria-label="环境温度" type="range" min="-26" max="-3" step="1" value={value.temperature} onChange={e=>change({...value,temperature:+e.target.value})}/></label>
    <label>过饱和度<b>{value.humidity}%</b><input aria-label="过饱和度" type="range" min="30" max="100" value={value.humidity} onChange={e=>change({...value,humidity:+e.target.value})}/></label>
    <small>环境改变从下一生长步生效，已结晶部分保留。</small>
  </section>
}
