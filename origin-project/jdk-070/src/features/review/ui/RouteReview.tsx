import type {RouteStep} from '../../../shared/document'
import {seamEvents} from '../lib/frames'
import {faceName} from '../model/face'
export function RouteReview({history,index,setIndex,playing,play}:{history:RouteStep[];index:number|null;setIndex:(frame:number|null)=>void;playing:boolean;play:()=>void}) {
  return <section className="replay"><div className="replayHeader"><h2>路线回看</h2>
    <div><button disabled={!history.length} onClick={play}>{playing?'暂停回放':'播放路线'}</button>
    <button disabled={index===null} onClick={()=>setIndex(null)}>返回当前</button></div></div>
    <label><span>{index??history.length} / {history.length}</span><input aria-label="回放步序" type="range" min="0" max={Math.max(1,history.length)} value={index??history.length} disabled={!history.length} onChange={e=>setIndex(+e.target.value)}/></label>
    <div className="crossings">{seamEvents(history).map(({index,step})=><button key={index} onClick={()=>setIndex(index)}>第 {index} 步 · {faceName(step.from.facing)} → {faceName(step.to.facing)}</button>)}
    {!history.some(step=>step.seam)&&<small>穿过接缝后可核对两侧朝向</small>}</div>
  </section>
}
