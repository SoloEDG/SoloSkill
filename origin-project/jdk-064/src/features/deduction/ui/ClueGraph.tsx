import type {Reading} from '../../../shared/document';
import {SYMBOLS} from '../../../shared/document';
export function ClueGraph({readings,links}:{readings:Reading[];links:{from:string;to:string;known:boolean}[]}) {
  return <div className="clue-graph" aria-label="潮先于灯，灯先于归的有效证据关系">{SYMBOLS.map((s,i)=><div className="clue-step" key={s}><div className={'clue-node '+(readings.some(r=>r.symbol===s&&r.valid)?'found':'')}><strong>{s}</strong><small>{readings.some(r=>r.symbol===s&&r.valid)?'已辨认':'待寻找'}</small></div>{i<2&&<span className={links[i].known?'linked':''} aria-label={links[i].known?'关系已支持':'关系待证'}>→</span>}</div>)}</div>;
}
