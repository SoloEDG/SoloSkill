import type {World} from '../../../shared/world'
import {plates} from '../../map'
import {unlocked} from '../model/status'
export function NetworkPanel({frame}:{frame:World}) {
  return <section className="network"><h2>机关连接</h2>
    {plates.map((p,index)=><div className="node" key={p.name}><i style={{color:p.color}}>{frame.plates[index]?'●':'○'}</i><span>{p.name}</span><code>{p.position.x},{p.position.y},{p.position.z} · W{p.position.w}</code></div>)}
    <div className="gate"><span>联锁门 · W2</span><strong data-testid="gateway">{unlocked(frame)?'已开启':'双触点未齐'}</strong></div>
  </section>
}
