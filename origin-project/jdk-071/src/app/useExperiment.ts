import {useLayoutEffect,useRef,useState} from 'react'
import type {Frame,Pendulum,Platform,Sample,Trial} from '../shared/document'
import {createRotor,defaults,newPendulum} from '../features/pendulums'
import {defaultPlatform} from '../features/platform'
import {dt,evolve,historyLimit,sampleEvery} from '../features/simulation'
import {sample} from '../features/analysis'
import {capture} from '../features/trials'

function zero(items:Pendulum[]):Frame {return {time:0,x:0,vx:0,rotors:items.map(createRotor)}}
export function useExperiment() {
  const [items,setItems]=useState(defaults)
  const [platform,setPlatform]=useState(defaultPlatform)
  const [running,setRunning]=useState(false)
  const [frame,setFrame]=useState(()=>zero(defaults))
  const [samples,setSamples]=useState<Sample[]>([])
  const [trials,setTrials]=useState<Trial[]>([])
  const [selected,setSelected]=useState<number|null>(null)
  const live=useRef(frame), trace=useRef<Sample[]>([]), ticks=useRef(0), nextId=useRef(4)
  const sync=(current:Frame,records:Sample[])=>{
    live.current=current;trace.current=records;setFrame(current);setSamples(records)
  }
  useLayoutEffect(()=>{
    if(!running)return
    let last=performance.now(),remainder=0,animation=0
    function loop(now:number) {
      remainder+=Math.min((now-last)/1000,.06)
      last=now
      let next=live.current
      let records=trace.current
      const batch:Sample[]=[]
      while(remainder>=dt){
        next=evolve(next,items,platform)
        remainder-=dt
        if(++ticks.current%sampleEvery===0)batch.push(sample(next,items))
      }
      if(batch.length)records=[...records,...batch].slice(-historyLimit)
      sync(next,records)
      animation=requestAnimationFrame(loop)
    }
    animation=requestAnimationFrame(loop)
    return ()=>cancelAnimationFrame(animation)
  },[running,items,platform])
  function change(next:Pendulum[]) {
    setItems(next)
    const current=live.current
    if(current.time===0){sync(zero(next),[]);return}
    const previous=new Map(current.rotors.map(rotor=>[rotor.id,rotor]))
    sync({...current,rotors:next.map(item=>previous.get(item.id)??createRotor(item))},trace.current)
  }
  return {items,platform,running,frame,samples,trials,selected,
    toggle:()=>setRunning(!running),
    reset:()=>{setRunning(false);ticks.current=0;sync(zero(items),[])},
    edit:(id:number,key:'bpm'|'phase',value:number)=>{
      const next=items.map(p=>p.id===id?{...p,[key]:value}:p)
      change(next)
      if(key==='phase'&&live.current.time>0){
        ticks.current=0
        sync(zero(next),[])
      }
    },
    base:(key:'mass'|'friction',value:number)=>setPlatform((old:Platform)=>({...old,[key]:value})),
    add:()=>change([...items,newPendulum(nextId.current++,items.length)]),
    remove:(id:number)=>change(items.filter(item=>item.id!==id)),
    select:setSelected,
    save:()=>{const trial=capture(live.current,items,platform,trace.current,trials.length+1);setTrials([...trials,trial]);setSelected(trials.length)}
  }
}
