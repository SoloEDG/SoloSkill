import type {Dance} from '../../../shared/document'
import {timeLabel} from '../lib/time'
export function HivePanel({dances,selected,onSelect}:{dances:Dance[];selected:number;onSelect:(id:number)=>void}) {
  return <section className="hivePanel">
    <div className="sectionHead"><h2>蜂巢观察</h2><span>{dances.length} 段舞讯</span></div>
    <div className="danceList">{dances.slice().reverse().map(dance=>
      <button key={dance.id} className={selected===dance.id?'selected':''} onClick={()=>onSelect(dance.id)}>
        <span className="beeSymbol">✦</span><span><b>返巢蜂 {String(dance.id).padStart(2,'0')}</b>
        <small>{timeLabel(dance.at)} · {dance.yield>0?'蜜源招募':'蜜源枯竭，停止招募'}</small></span>
        <span className="tinyAngle">{dance.angle>180?Math.round(dance.angle-360):Math.round(dance.angle)}°</span>
      </button>
    )}</div>
  </section>
}
