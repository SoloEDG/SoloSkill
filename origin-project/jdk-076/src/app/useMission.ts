import {useEffect,useState} from 'react'
import type {Entry,Move} from '../shared/world'
import {newWorld} from '../features/map'
import {move as advance,keyMoves} from '../features/movement'
import {interact} from '../features/mechanisms'
import {downloadRoute,historyFrame} from '../features/history'

const initial=newWorld()
export function useMission() {
  const [history,setHistory]=useState<Entry[]>([])
  const [preview,setPreview]=useState<number|null>(null)
  const [pointer,point]=useState<number|null>(null)
  const [playing,setPlaying]=useState(false)
  const world=historyFrame(history,pointer,initial)
  const append=(command:Move|null)=>{
    if(pointer!==null)return
    setHistory(old=>{
      const current=historyFrame(old,null,initial)
      if(current.done)return old
      const entry=command?advance(current,command):{...interact(current),axis:null}
      return [...old,entry]
    })
    setPreview(null)
  }
  useEffect(()=>{
    function key(e:KeyboardEvent) {
      if(e.altKey||e.ctrlKey||e.metaKey||e.target instanceof HTMLElement&&e.target.closest('input,select,textarea'))return
      const command=keyMoves[e.key]
      const use=e.key===' '&&!(e.target instanceof HTMLElement&&e.target.closest('button'))
      if(!command&&!use)return
      e.preventDefault();append(command??null)
    }
    window.addEventListener('keydown',key)
    return ()=>window.removeEventListener('keydown',key)
  },[pointer])
  useEffect(()=>{
    if(!playing||pointer===null)return
    if(pointer>=history.length){setPlaying(false);return}
    const timer=setTimeout(()=>point(pointer+1),380)
    return ()=>clearTimeout(timer)
  },[playing,pointer,history.length])
  return {history,world,w:preview??world.player.w,setPreview,pointer,playing,
    event:(pointer===0?null:history[(pointer??history.length)-1])?.event,
    move:(command:Move)=>append(command),interact:()=>append(null),
    setPointer:(index:number|null)=>{setPlaying(false);point(index);setPreview(null)},
    playback:()=>{if(playing){setPlaying(false);return};setPreview(null);point(pointer===null||pointer>=history.length?0:pointer);setPlaying(true)},
    reset:()=>{setPlaying(false);point(null);setPreview(null);setHistory([])},
    download:()=>downloadRoute(initial,history)
  }
}
