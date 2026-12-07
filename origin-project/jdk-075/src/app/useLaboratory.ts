import {useEffect,useRef,useState} from 'react'
import type {Environment,Experiment,Record,Seed} from '../shared/document'
import {center,initialize} from '../features/nucleus'
import {evolve,metrics} from '../features/growth'
import {capture,download} from '../features/comparison'

const initialSeed:Seed={shape:'hexagon',rotation:0,noise:11}
const initialEnvironment:Environment={temperature:-15,humidity:92}
function create(id:number,seed:Seed,environment:Environment):Experiment {
  return {id,name:'实验 '+String(id).padStart(2,'0'),seed,environment,
    history:[{tick:0,...environment}],crystal:initialize(seed,environment.humidity)}
}
export function useLaboratory() {
  const [experiment,setExperiment]=useState(()=>create(1,initialSeed,initialEnvironment))
  const [running,setRunning]=useState(false)
  const [selected,setSelected]=useState(center)
  const [records,setRecords]=useState<Record[]>([])
  const [chosen,choose]=useState<number|null>(null)
  const [showVapor,setShowVapor]=useState(true)
  const nextId=useRef(2)
  const step=(count:number)=>{
    setExperiment(current=>{
      if(current.crystal.tick>=2400||metrics(current.crystal).boundary)return current
      let state=current.crystal
      for(let i=0;i<count&&state.tick<2400;i++)state=evolve(state,current.environment,current.seed)
      return {...current,crystal:state}
    })
  }
  useEffect(()=>{
    if(!running)return
    const timer=setInterval(()=>step(6),40)
    return ()=>clearInterval(timer)
  },[running])
  const bounded=experiment.crystal.tick>=2400||metrics(experiment.crystal).boundary
  useEffect(()=>{if(bounded)setRunning(false)},[bounded])
  const save=()=>{
    setRecords(old=>[...old,capture(experiment,old.length+1)])
    choose(records.length)
  }
  return {experiment,running,records,chosen,choose,showVapor,setShowVapor,selected,setSelected,step,bounded,
    toggle:()=>setRunning(!running),save,
    environment:(environment:Environment)=>setExperiment(current=>{
      const last=current.history.at(-1)!
      const entry={tick:current.crystal.tick,...environment}
      const history=last.tick===entry.tick?[...current.history.slice(0,-1),entry]:[...current.history,entry]
      return {...current,environment,history}
    }),
    seed:(seed:Seed)=>{setRunning(false);save();setExperiment(create(nextId.current++,seed,experiment.environment))},
    fork:()=>{setRunning(false);save();setExperiment(create(nextId.current++,experiment.seed,experiment.environment))},
    exportData:()=>download(records,experiment)
  }
}
