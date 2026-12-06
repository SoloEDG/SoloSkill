import {Move,RotateCcw} from 'lucide-react';
import type {Folio,Offset,Band} from '../../../shared/document';
import {alignmentError,alignmentLabel} from '../model/alignment';
export function AlignPanel({folio,offset,band,move}:{folio:Folio;offset:Offset;band:Band;move:(o:Offset)=>void}) {
  return <section className="panel"><h2><Move size={16}/> 图层配准</h2><p className="hint">以纸面上下两组十字为参照</p>
    {(['x','y'] as const).map(key=><label className="slider" key={key}>{key==='x'?'水平位移':'垂直位移'}<output>{offset[key]} px</output><input type="range" min="-20" max="20" value={offset[key]} disabled={band==='visible'} aria-label={key==='x'?'水平位移':'垂直位移'} onChange={e=>move({...offset,[key]:+e.target.value})}/></label>)}
    <p className={'align-status '+(alignmentError(folio,offset)<1.5?'good':'')} role="status">{band==='visible'?'可见光作为配准基准':alignmentLabel(alignmentError(folio,offset))}</p>
    <button className="quiet" onClick={()=>move({x:0,y:0})}><RotateCcw size={14}/> 归零</button>
  </section>;
}
