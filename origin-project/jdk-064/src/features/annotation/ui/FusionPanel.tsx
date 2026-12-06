import {Layers} from 'lucide-react';
import type {Setting} from '../../../shared/document';
export function FusionPanel({setting,mix,clear}:{setting:Setting;mix:(n:number)=>void;clear:()=>void}) {
  return <section className="fusion-bar"><span><Layers size={15}/> {setting.region?'选区内融合':'整页光谱观察'}</span>
    <label>光谱占比 <input type="range" min=".2" max="1" step=".05" value={setting.mix} disabled={!setting.region||setting.band==='visible'} aria-label="融合比例" onChange={e=>mix(+e.target.value)}/><output>{Math.round(setting.mix*100)}%</output></label>
    <button className="quiet" disabled={!setting.region} onClick={clear}>取消选区</button>
  </section>;
}
