import {useEffect,useRef,useState} from 'react'
import type {Drawing,Stroke} from '../../../shared/document'
import {drawOriginal} from '../lib/paint'
import {pointInCanvas,appendPoint} from '../lib/stroke'
import {inks,presetLabels} from '../model/presets'
export function OriginalPanel({drawing,update}:{drawing:Drawing;update:(drawing:Drawing)=>void}) {
 const canvas=useRef<HTMLCanvasElement>(null)
 const active=useRef<Stroke|null>(null)
 const [ink,setInk]=useState(inks[0])
 useEffect(()=>{const ctx=canvas.current?.getContext('2d');if(ctx)drawOriginal(ctx,drawing)},[drawing])
 const commit=()=>{if(active.current){update({...drawing,strokes:[...drawing.strokes,active.current]});active.current=null}}
 return <section className="original"><div className="sectionHead"><h2>原始图案</h2><button disabled={!drawing.strokes.length} onClick={()=>update({...drawing,strokes:drawing.strokes.slice(0,-1)})}>撤笔</button></div>
 <canvas ref={canvas} width="300" height="300" aria-label="可绘制的原始图案" role="img"
 onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);active.current={color:ink,width:7,points:[pointInCanvas(e.currentTarget,e)]}}}
 onPointerMove={e=>{if(active.current){active.current=appendPoint(active.current,pointInCanvas(e.currentTarget,e));const ctx=e.currentTarget.getContext('2d');if(ctx)drawOriginal(ctx,{...drawing,strokes:[...drawing.strokes,active.current]})}}}
 onPointerUp={commit} onPointerCancel={commit}/>
 <div className="presets">{Object.entries(presetLabels).map(([id,label])=><button key={id} aria-pressed={drawing.preset===id} onClick={()=>update({preset:id as Drawing['preset'],strokes:[]})}>{label}</button>)}</div>
 <div className="inks"><span>画笔</span>{inks.map(color=><button key={color} style={{background:color}} aria-label={'画笔 '+color} aria-pressed={ink===color} onClick={()=>setInk(color)}/>)}</div>
 </section>
}
