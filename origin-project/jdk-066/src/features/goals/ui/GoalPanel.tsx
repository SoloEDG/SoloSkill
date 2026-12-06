import type { Session } from '../../../shared/types';
import { evaluate,downloadSession } from '../lib/evaluate';
export function GoalPanel({session,reset,verify}:{session:Session;reset:()=>void;verify:()=>void}) {
  const result=evaluate(session);
  return <section className="panel"><h2>关卡判定</h2><div className="targets">{result.counts.map(bin=><article key={bin.id}><header><strong>{bin.label}</strong><span>{bin.count} / {bin.target}</span></header><progress max={bin.target} value={bin.count}/><small>混入异色 {bin.foreign} 粒</small></article>)}</div>
    <button className="primary full" onClick={verify}>验收当前计量</button>{session.solved&&<p className="success" role="status">本关目标已完成</p>}
    <div className="pair"><button onClick={reset}>重置本关</button><button onClick={()=>downloadSession(session)}>下载过程</button></div>
    <ol className="events">{session.history.slice(0,5).map((event,i)=><li key={i}><time>{event.tick}</time>{event.text}</li>)}</ol>
  </section>;
}
