import type {Flight} from '../../../shared/document'
export function flightStage(flight:Flight|null) {
  if(!flight) return {label:'采集蜂在巢内',progress:0}
  const ratio=flight.elapsed/flight.duration
  const label=flight.phase==='out'?'正在前往花源':flight.phase==='harvest'?'正在验证与采集':'携带花蜜返巢'
  return {label,progress:ratio*100}
}
