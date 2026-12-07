import {SampleShelf} from '../features/samples'
import {TracingDesk} from '../features/tracing'
import {Comparison} from '../features/comparison'
import {Chronology} from '../features/chronology'
import {Evidence} from '../features/evidence'
import {useTimbers} from './useTimbers'
export function Workspace() {
  const run=useTimbers()
  return <main><header className="mast"><div><span className="eyebrow">DENDROCHRONOLOGY / 山河木材档案</span><h1>木年拼图</h1><p>把生长的痕迹，接成同一条时间。</p></div><button onClick={run.reset}>重新排年</button></header>
    <div className="workspace"><aside><SampleShelf samples={run.samples} selected={run.selected} select={run.select}/><Evidence archives={run.archives} current={run.current} save={run.save}/></aside>
      <div className="desk"><TracingDesk sample={run.sample} index={run.index} select={run.setIndex} damage={run.damage} missing={run.missing} width={run.width}/>
        <Chronology samples={run.samples} pairs={run.pairs} selected={run.selected} select={run.select} place={run.place}/>
        <Comparison samples={run.samples} selected={run.sample} pairs={run.pairs} place={year=>run.place(run.selected,year)}/>
        <div className="verdict" role="status">{run.verdict}</div>
      </div></div>
  </main>
}
