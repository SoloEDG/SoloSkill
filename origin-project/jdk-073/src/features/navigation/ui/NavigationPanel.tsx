import type {Flight,Weather} from '../../../shared/document'
import {windName} from '../model/weather'
export function NavigationPanel({bearing,distance,setBearing,setDistance,weather,setWeather,plan,onDispatch,disabled}:{bearing:number;distance:number;setBearing:(n:number)=>void;setDistance:(n:number)=>void;weather:Weather;setWeather:(w:Weather)=>void;plan:Flight;onDispatch:()=>void;disabled:boolean}) {
  return <section className="navigationPanel">
    <div className="guess"><label>方位 <b>{bearing.toFixed(0)}°</b><input aria-label="飞行方位" type="range" min="0" max="359" value={bearing} onChange={e=>setBearing(+e.target.value)}/></label>
    <label>距离 <b>{distance} m</b><input aria-label="飞行距离" type="range" min="200" max="1000" step="50" value={distance} onChange={e=>setDistance(+e.target.value)}/></label></div>
    <div className="weather"><label>风吹向 <select aria-label="风吹向" value={weather.direction} onChange={e=>setWeather({...weather,direction:+e.target.value})}>{Array.from({length:8},(_,i)=><option value={i*45} key={i}>{windName(i*45)}</option>)}</select></label>
      <label>风力 <select aria-label="风力" value={weather.strength} onChange={e=>setWeather({...weather,strength:+e.target.value})}><option value="0">平静</option><option value="0.4">微风</option><option value="0.9">强风</option></select></label>
    </div>
    <div className="plan"><span>往返约 <b>{plan.duration} 分钟</b></span><span>消耗 <b>{plan.cost} 单位蜜</b></span><button className="primary" disabled={disabled} onClick={onDispatch}>派遣采集蜂 ↗</button></div>
  </section>
}
