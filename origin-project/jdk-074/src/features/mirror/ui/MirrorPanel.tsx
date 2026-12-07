import type {Mirror} from '../../../shared/document'
import {mirrorLimits} from '../model/defaults'
const labels={radius:'底面半径',height:'镜面高度',x:'左右摆位',y:'前后摆位'}
export function MirrorPanel({mirror,update}:{mirror:Mirror;update:(mirror:Mirror)=>void}) {
 return <section className="settings"><h2>镜面形状</h2><div className="switch">
 {(['cylinder','cone'] as const).map(kind=><button key={kind} aria-pressed={mirror.kind===kind} onClick={()=>update({...mirror,kind})}>{kind==='cylinder'?'圆柱镜':'圆锥镜'}</button>)}</div>
 {Object.entries(mirrorLimits).map(([key,limits])=><label key={key}><span>{labels[key as keyof typeof labels]} <b>{mirror[key as keyof typeof mirrorLimits]} mm</b></span>
 <input aria-label={labels[key as keyof typeof labels]} type="range" {...limits} value={mirror[key as keyof typeof mirrorLimits]} onChange={e=>update({...mirror,[key]:+e.target.value})}/></label>)}
 </section>
}
