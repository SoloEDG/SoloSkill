import type {Viewpoint} from '../../../shared/document'
import {viewLimits} from '../model/defaults'
import {describeView} from '../lib/format'
export function ViewPanel({view,update,locked,toggleLock}:{view:Viewpoint;update:(view:Viewpoint)=>void;locked:boolean;toggleLock:()=>void}) {
 const description=describeView(view)
 return <section className="settings"><h2>观察视点</h2>
 {Object.entries(viewLimits).map(([key,{label,...limits}])=><label key={key}><span>{label}<b>{view[key as keyof Viewpoint]}{key==='azimuth'?'°':' mm'}</b></span>
 <input aria-label={label} type="range" {...limits} value={view[key as keyof Viewpoint]} onChange={e=>update({...view,[key]:+e.target.value})}/></label>)}
 <p className="caption">仰角 {description.elevation} · {description.side}</p>
 <button className="lock" aria-pressed={locked} onClick={toggleLock}>固定纸稿 · 试换眼位</button></section>
}
