import {useEffect,useRef} from 'react'
import type {Mapping,Mirror} from '../../../shared/document'
import {drawPlacement} from '../../mirror'
import {paperMm,paperPixels} from '../../../shared/document'
export function MappingPanel({paper,preview,mapping,mirror}:{paper:HTMLCanvasElement;preview:HTMLCanvasElement;mapping:Mapping;mirror:Mirror}) {
 const sheet=useRef<HTMLCanvasElement>(null),reflection=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{
  const ctx=sheet.current?.getContext('2d')
  if(ctx){ctx.clearRect(0,0,paperPixels,paperPixels);ctx.drawImage(paper,0,0);drawPlacement(ctx,mirror,paperPixels,paperMm)}
  const reflected=reflection.current?.getContext('2d')
  reflected?.drawImage(preview,0,0)
 },[paper,preview,mirror])
 return <div className="mapped"><section className="paper"><div className="sectionHead"><h2>纸面畸变图</h2><span>420 × 420 mm</span></div><canvas ref={sheet} width={paperPixels} height={paperPixels} role="img" aria-label="纸面畸变图案"/></section>
 <section className="reflection"><div className="sectionHead"><h2>镜中还原</h2><span>{(mapping.coverage*100).toFixed(0)}% 可达纸面</span></div><canvas ref={reflection} width={mapping.width} height={mapping.height} role="img" aria-label="真实纸面反射预览"/><p className="caption">按当前眼位观看 · 灰色镜面未映到纸内</p></section></div>
}
