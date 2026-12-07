import type {Entry} from '../../../shared/world'
import {pathCaption} from '../model/steps'
import {summarizeRoute} from '../lib/summary'
export function RoutePanel({history,pointer,setPointer,playing,toggle,download}:{history:Entry[];pointer:number|null;setPointer:(index:number|null)=>void;playing:boolean;toggle:()=>void;download:()=>void}) {
  const summary=summarizeRoute(history,pointer)
  return <section className="route"><div className="sectionHead"><h2>路径记录</h2><div><button disabled={!history.length} onClick={toggle}>{playing?'暂停回看':'播放路径'}</button><button disabled={pointer===null} onClick={()=>setPointer(null)}>返回当前</button><button disabled={!history.length} onClick={download}>下载路线</button></div></div>
    <label><span>{pointer??history.length} / {history.length} 步</span><input type="range" min="0" max={Math.max(1,history.length)} value={pointer??history.length} aria-label="路线步序" disabled={!history.length} onChange={e=>setPointer(+e.target.value)}/></label>
    {!!history.length&&<p>跨切片 {summary.crossings} 次 · 受阻 {summary.obstacles} 次 · W {summary.slices.join(" → ")}</p>}
    {history.length?<ol>{history.slice(-18).map((entry,i)=>{
      const num=Math.max(0,history.length-18)+i+1
      return <li key={num}><button aria-pressed={pointer===num} onClick={()=>setPointer(num)}>{pathCaption(entry,num)}</button></li>
    })}</ol>:<p>首次移动后可沿步序检查机关、邮匣和切片。</p>}
  </section>
}
