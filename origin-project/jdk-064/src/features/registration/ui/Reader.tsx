import {useEffect,useRef,useState} from 'react';
import type {Folio,Setting,Point,Rect} from '../../../shared/document';
import {SHEET} from '../../../shared/document';
import {bounds,clamp} from '../../../shared/math';
import {compose} from '../lib/compose';

export function Reader({folio,setting,select}:{folio:Folio;setting:Setting;select:(r:Rect|null)=>void}) {
  const ref=useRef<HTMLCanvasElement>(null);
  const [anchor,setAnchor]=useState<Point|null>(null);
  useEffect(()=>{const ctx=ref.current?.getContext('2d');if(ctx)compose(ctx,folio,setting);},[folio,setting]);
  function point(e:React.PointerEvent<HTMLCanvasElement>) {
    const b=e.currentTarget.getBoundingClientRect();
    return {x:clamp((e.clientX-b.left)*SHEET.width/b.width,0,SHEET.width),y:clamp((e.clientY-b.top)*SHEET.height/b.height,0,SHEET.height)};
  }
  const r=setting.region;
  return <div className="reader" data-testid="reader">
    <canvas ref={ref} width={SHEET.width} height={SHEET.height} aria-label="古卷多光谱图像，拖动框选融合与标注区域"
      onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);setAnchor(point(e));select(null);}}
      onPointerMove={e=>{if(anchor)select(bounds(anchor,point(e)));}}
      onPointerUp={e=>{if(anchor){const r=bounds(anchor,point(e));select(r.width>10&&r.height>10?r:null);}setAnchor(null);}}/>
    {r&&<div className="selection" style={{left:r.x/SHEET.width*100+'%',top:r.y/SHEET.height*100+'%',width:r.width/SHEET.width*100+'%',height:r.height/SHEET.height*100+'%'}}><span>局部融合</span></div>}
  </div>;
}
