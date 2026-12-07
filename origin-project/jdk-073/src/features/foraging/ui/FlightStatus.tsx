import type {Flight} from '../../../shared/document'
import {flightStage} from '../model/progress'
export function FlightStatus({flight,running,onToggle,onStep}:{flight:Flight|null;running:boolean;onToggle:()=>void;onStep:()=>void}) {
  const status=flightStage(flight)
  return <section className="flightStatus"><div className="sectionHead"><h2>{status.label}</h2>
    <span>{flight?flight.elapsed+' / '+flight.duration+' min':'等待出发'}</span></div>
    <progress value={status.progress} max="100"/>
    <div className="flightActions"><span>{flight?'本航次按出发风况推进，抵达后实测。':'选择一段舞讯，圈定推测落点。'}</span>
      <button disabled={!flight} onClick={onStep}>推进 1 分钟</button><button disabled={!flight} onClick={onToggle}>{running?'暂停飞行':'自动飞行'}</button>
    </div>
  </section>
}
