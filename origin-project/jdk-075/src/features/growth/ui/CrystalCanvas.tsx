import {useEffect,useRef} from 'react'
import type {Crystal} from '../../../shared/document'
import {cells} from '../../nucleus'
import {drawCrystal,position} from '../lib/drawCrystal'
export function CrystalCanvas({state,selected,select,showVapor}:{state:Crystal;selected:number|null;select:(id:number)=>void;showVapor:boolean}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  useEffect(()=>{
    const context=canvas.current?.getContext('2d')
    if(context)drawCrystal(context,state,selected,showVapor)
  },[state,selected,showVapor])
  return <canvas ref={canvas} width={560} height={510} role="img" aria-label="可点选局部的雪花晶体" onClick={e=>{
    const rect=e.currentTarget.getBoundingClientRect()
    const x=(e.clientX-rect.left)*560/rect.width,y=(e.clientY-rect.top)*510/rect.height
    let distance=Infinity,index=0
    cells.forEach((cell,id)=>{
      const point=position(cell.q,cell.r)
      const next=(point.x-x)**2+(point.y-y)**2
      if(next<distance){distance=next;index=id}
    })
    if(distance<130)select(index)
  }}/>
}
