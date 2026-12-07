import {useEffect,useState} from 'react'
import type {Move,Route} from '../shared/document'
import {boxes,budget,columns,depot,gates} from '../features/band'
import {blocked} from '../features/gates'
import {deliver} from '../features/mail'
import {replayFrame} from '../features/review'
import {keyActions,propose} from '../features/walk'

function initial():Route {return {pose:depot,spent:0,delivered:[],history:[]}}
function advance(route:Route,action:Move):Route {
  if(route.spent>=budget||route.delivered.length===boxes.length) return route
  const {pose}=route
  const proposal=propose(pose,action,columns)
  const obstruction=proposal.message||blocked(gates,pose,proposal.to,route.delivered)
  const delivery=action==='mail'?deliver(boxes,pose,route.delivered):{delivered:route.delivered,message:''}
  const to=obstruction?pose:proposal.to
  const spent=route.spent+1
  const entry={from:pose,to,action,seam:proposal.seam&&!obstruction,message:obstruction||delivery.message,delivered:delivery.delivered,spent}
  return {pose:to,spent,delivered:delivery.delivered,history:[...route.history,entry]}
}
export function useRoute() {
  const [route,setRoute]=useState(initial)
  const [index,setIndex]=useState<number|null>(null)
  const [playing,setPlaying]=useState(false)
  const spend=(action:Move)=>{if(index===null) setRoute(old=>advance(old,action))}
  useEffect(()=>{
    const listener=(e:KeyboardEvent)=>{
      const move=keyActions[e.key]
      if(!move||index!==null||e.altKey||e.ctrlKey||e.metaKey||(e.target instanceof HTMLElement&&e.target.closest('input,select,textarea,[contenteditable=true]'))) return
      if(e.key===' '&&e.target instanceof HTMLElement&&e.target.closest('button')) return
      e.preventDefault()
      setRoute(old=>advance(old,move))
    }
    window.addEventListener('keydown',listener)
    return ()=>window.removeEventListener('keydown',listener)
  },[index])
  useEffect(()=>{
    if(!playing) return
    if(index===null||index>=route.history.length){setPlaying(false);return}
    const timer=window.setTimeout(()=>setIndex(index+1),390)
    return ()=>clearTimeout(timer)
  },[index,playing,route.history.length])
  return {route,index,playing,view:index===null?route:replayFrame(route,index,depot),spend,
    reset:()=>{setRoute(initial());setIndex(null);setPlaying(false)},
    setIndex:(frame:number|null)=>{setIndex(frame);setPlaying(false)},
    play:()=>{if(playing) setPlaying(false);else {if(index===null||index>=route.history.length) setIndex(0);setPlaying(true)}}
  }
}
