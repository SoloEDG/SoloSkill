import {useEffect,useState} from 'react'
import type {Weather} from '../shared/document'
import {initialColony} from '../features/hive'
import {initialWeather,flightPlan} from '../features/navigation'
import {canAfford} from '../features/resources'
import {advance} from './advance'
export function useColony() {
  const [state,setState]=useState(initialColony)
  const [selected,setSelected]=useState(1)
  const [bearing,setBearing]=useState(60)
  const [distance,setDistance]=useState(600)
  const [weather,setWeather]=useState<Weather>(initialWeather)
  const [running,setRunning]=useState(false)
  const plan=flightPlan(bearing,distance,weather)
  useEffect(()=>{
    if(!running||!state.flight)return
    const timer=setInterval(()=>setState(previous=>advance(previous)),350)
    return ()=>clearInterval(timer)
  },[running,!!state.flight])
  useEffect(()=>{if(!state.flight)setRunning(false)},[state.flight])
  const dispatch=()=>{
    setState(previous=>canAfford(previous,plan.cost)?{...previous,
      honey:previous.honey-plan.cost,flight:plan,
      logs:[...previous.logs,{at:previous.time,text:'派遣采集蜂，预留往返消耗 '+plan.cost+' 单位蜜。'}]}:previous)
  }
  return {state,selected,setSelected,bearing,setBearing,distance,setDistance,weather,setWeather,plan,running,
    dispatch,step:()=>setState(advance),toggle:()=>setRunning(!running),
    decode:(angle:number,range:number)=>{setBearing(angle);setDistance(range)},
    wait:()=>setState(previous=>previous.flight?previous:{...previous,time:previous.time+30}),
    restart:()=>{setRunning(false);setState(initialColony());setSelected(1);setBearing(60);setDistance(600);setWeather(initialWeather)}}
}
