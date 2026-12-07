import type {Colony} from '../../../shared/document'
import {colonyStatus,honeyTarget} from '../model/objective'
import {remainingNectar} from '../lib/account'
export function ResourcePanel({state,sun,wait,restart}:{state:Colony;sun:number;wait:()=>void;restart:()=>void}) {
  return <section className="resourcePanel"><div className="resourceTop"><span>蜂群资源</span><b data-testid="honey">{state.honey}</b><small>/ {honeyTarget} 单位蜜</small></div>
    <progress value={state.honey} max={honeyTarget}/>
    <output role="status">{colonyStatus(state.honey,remainingNectar(state),!!state.flight)}</output>
    <div className="sun"><span>☀ 当前太阳方位</span><b data-testid="sun">{sun.toFixed(1)}°</b></div>
    <div className="resourceActions"><button disabled={!!state.flight} onClick={wait}>等待 30 分钟</button><button onClick={restart}>新的一天</button></div>
  </section>
}
