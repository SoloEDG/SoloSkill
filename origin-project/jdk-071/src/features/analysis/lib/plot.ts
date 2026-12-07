import type {Pendulum,Sample,Trial} from '../../../shared/document'
import {wrapPhase} from '../../../shared/math'
export function drawPlot(ctx:CanvasRenderingContext2D,samples:Sample[],items:Pendulum[],reference:Trial|null) {
  ctx.clearRect(0,0,840,205)
  const left=45,right=821,top=12,bottom=174,mid=(top+bottom)/2
  ctx.font='11px monospace';ctx.textAlign='right';ctx.textBaseline='middle'
  for(const [label,y] of [['+180°',top],['0°',mid],['−180°',bottom]] as const) {
    ctx.fillStyle='#53647b';ctx.fillText(label,left-6,y)
    ctx.strokeStyle='#bcc8d6';ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke()
  }
  const end=samples.at(-1)?.time??0
  const span=12
  const start=Math.max(0,end-span)
  ctx.textAlign='center'
  for(let i=0;i<=6;i++){
    const px=left+(right-left)*i/6
    ctx.strokeStyle='#d2dce7';ctx.beginPath();ctx.moveTo(px,top);ctx.lineTo(px,bottom);ctx.stroke()
    ctx.fillStyle='#53647b';ctx.fillText((start+i*2).toFixed(0)+' s',px,192)
  }
  const plot=(series:Sample[],pendulums:Pendulum[],shift:number,ghost:boolean)=>{
    ctx.lineWidth=ghost?1.3:1.8;ctx.globalAlpha=ghost?.55:1;ctx.setLineDash(ghost?[5,4]:[])
    const leader=pendulums[0]?.id
    if(leader===undefined)return
    for(const item of pendulums.slice(1)){
      ctx.strokeStyle=item.color;ctx.beginPath()
      let previous:number|undefined
      for(const s of series){
        const time=s.time+shift, own=s.phases[item.id], other=s.phases[leader]
        if(time<start||time>start+span||own===undefined||other===undefined){previous=undefined;continue}
        const phase=wrapPhase(own-other)
        const x=left+(time-start)/span*(right-left)
        const y=mid-phase/Math.PI*(bottom-top)/2
        if(previous===undefined||Math.abs(phase-previous)>Math.PI)ctx.moveTo(x,y)
        else ctx.lineTo(x,y)
        previous=phase
      }
      ctx.stroke()
    }
    ctx.globalAlpha=1;ctx.setLineDash([])
  }
  if(reference) plot(reference.samples,reference.pendulums,end-reference.time,true)
  plot(samples,items,0,false)
}
