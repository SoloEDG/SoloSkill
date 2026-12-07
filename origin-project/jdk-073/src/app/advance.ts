import type {Colony} from '../shared/document'
import {sunAt} from '../features/hive'
import {makeDance} from '../features/dance'
import {locateFlower,harvest} from '../features/foraging'
export function advance(state:Colony):Colony {
  if(!state.flight)return state
  const flight={...state.flight,elapsed:state.flight.elapsed+1}
  const time=state.time+1
  const arrival=flight.outward
  let flowers=state.flowers
  let logs=state.logs
  if(flight.phase==='out'&&flight.elapsed>=arrival){
    const found=locateFlower(flowers,flight.bearing,flight.distance)
    flight.phase='harvest'
    if(found){
      const result=harvest(found)
      flight.flowerId=found.id;flight.collected=result.amount
      flowers=flowers.map(f=>f.id===found.id?result.flower:f)
      logs=[...logs,{at:time,text:found.name+'已验证，采得 '+result.amount+' 单位，剩余 '+result.flower.nectar+'。'}]
    }else logs=[...logs,{at:time,text:'推测落点没有花源，空载返巢。'}]
  }
  if(flight.elapsed>=arrival+2)flight.phase='home'
  if(flight.elapsed<flight.duration)return {...state,time,flight,flowers,logs}
  const source=flowers.find(f=>f.id===flight.flowerId)
  const dance=source?makeDance(source,time,sunAt(time),state.nextDance,source.nectar>0?flight.collected:0):null
  return {...state,time,flight:null,flowers,honey:state.honey+flight.collected,
    dances:dance?[...state.dances,dance]:state.dances,
    nextDance:state.nextDance+(dance?1:0),
    logs:[...logs,{at:time,text:'采集蜂返巢，入库 '+flight.collected+' 单位蜜。'+(source&&source.nectar===0?'花源枯竭，停止招募。':'')}]}
}
