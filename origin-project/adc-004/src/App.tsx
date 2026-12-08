import { useMemo, useState } from 'react'
import { Activity, AlertTriangle, ArrowDownWideNarrow, Boxes, CircleCheck, Clock3, FileClock, Gauge, Play, Radio, RotateCcw, ShieldAlert, SlidersHorizontal } from 'lucide-react'
import { emptyState, ingest, streamFixture, type EventRecord, type Policies } from './domain'

const nav = [
  { label: '事件接入', icon: Radio }, { label: '滑动窗口', icon: Activity }, { label: '状态快照', icon: FileClock }, { label: '不变量监测', icon: ShieldAlert }, { label: '诊断报告', icon: Gauge },
]

export function App() {
  const [active, setActive] = useState(3)
  const [policies, setPolicies] = useState<Policies>({ duplicates: 'ignore', late: 'include', ordering: 'event-time' })
  const [index, setIndex] = useState(7)
  const [state, setState] = useState(() => {
    let next = emptyState()
    for (const event of streamFixture.slice(0, 8)) next = ingest(next, event, { duplicates: 'ignore', late: 'include', ordering: 'event-time' })
    return next
  })
  const [inject, setInject] = useState(true)
  const [windowSize, setWindowSize] = useState(10)
  const [arrivalClock, setArrivalClock] = useState(19)
  const windowEvents = useMemo(() => state.accepted.filter((event) => (event.windowMinute ?? event.minute) > state.watermark - windowSize), [state.accepted, state.watermark, windowSize])
  const windowTotal = windowEvents.reduce((sum, event) => sum + event.amount, 0)
  const windowBuckets = windowEvents.reduce<Record<string, number>>((buckets, event) => ({ ...buckets, [event.bucket]: (buckets[event.bucket] ?? 0) + event.amount }), { north: 0, south: 0, west: 0 })
  const bucketTotal = Object.values(windowBuckets).reduce((sum, amount) => sum + amount, 0) + (inject && state.count >= 8 ? 1 : 0)
  const coherent = Math.abs(windowTotal - bucketTotal) < .0001
  const faultVisible = inject && state.count >= 8
  const nextEvent = streamFixture[index % streamFixture.length]

  function addEvent(event: EventRecord) {
    setState((current) => ingest(current, event, policies, arrivalClock))
  }
  function reset() {
    let next = emptyState()
    for (const event of streamFixture.slice(0, 8)) next = ingest(next, event, policies)
    setState(next)
    setIndex(8)
    setArrivalClock(19)
  }

  return <main className="stream-app"><header className="stream-header"><div className="stream-brand"><span><Activity size={17}/></span><b>Invariant Stream Diagnostics<small>ONLINE AGGREGATION / PIPELINE A</small></b></div><div className="stream-head-right"><span><i/> ingest active</span><code>watermark {state.watermark}:00</code><button onClick={reset} aria-label="重置流"><RotateCcw size={14}/></button></div></header>
    <div className="stream-layout"><aside className="stream-nav"><div className="stream-label">DIAGNOSTICS</div>{nav.map(({label,icon:Icon},i)=><button key={label} className={i===active?'stream-nav-item active':'stream-nav-item'} onClick={()=>{setActive(i);document.getElementById(['events','window','snapshots','invariants','diagnostics'][i])?.scrollIntoView({behavior:'smooth',block:'center'})}}><Icon size={15}/>{label}{i===3&&faultVisible&&<i className="nav-alert"/>}</button>)}<div className="policy-box"><div className="stream-label">EVENT POLICY</div><label>重复事件<select value={policies.duplicates} onChange={e=>setPolicies({...policies,duplicates:e.target.value as Policies['duplicates']})}><option value="ignore">忽略</option><option value="apply">再次计入</option></select></label><label>迟到事件<select value={policies.late} onChange={e=>setPolicies({...policies,late:e.target.value as Policies['late']})}><option value="include">纳入窗口</option><option value="drop">丢弃</option></select></label><label>排序基准<select value={policies.ordering} onChange={e=>setPolicies({...policies,ordering:e.target.value as Policies['ordering']})}><option value="event-time">事件时间</option><option value="arrival-time">到达时间</option></select></label></div></aside>
      <section className="stream-main"><div className="stream-title"><div><div className="stream-crumb">STREAM / AGGREGATES / INVARIANT CHECK</div><h1>在线统计不变量</h1><p>持续接收事件，监测窗口总量与分桶汇总的一致性。</p></div><button className="ingest-btn" onClick={()=>{addEvent(nextEvent);setIndex(v=>v+1);setArrivalClock(v=>v+1)}}><Play size={14} fill="currentColor"/>接收下一事件</button></div>
        <div className="stream-kpis"><div><span>窗口总量</span><b>{windowTotal}</b><small>最近 {windowSize} 分钟</small></div><div><span>已接受事件</span><b>{state.count}</b><small>{state.dropped.length} dropped / ignored</small></div><div><span>分桶汇总</span><b>{bucketTotal}</b><small>north · south · west</small></div><div className={coherent?'kpi-ok':'kpi-bad'}><span>不变量</span><b>{coherent?'一致':'偏差 1'}</b><small>{coherent?'sum(bucket) = total':'diagnostic interval found'}</small></div></div>
        <div className="stream-content"><section id="window" className="stream-panel live-panel"><div className="stream-panel-head"><div><h2>滑动窗口统计</h2><p>事件时间窗口 · watermark {state.watermark}:00</p></div><label className="window-control">窗口<input type="range" min="4" max="14" value={windowSize} onChange={e=>setWindowSize(Number(e.target.value))}/><b>{windowSize}m</b></label></div><div className="bucket-list">{Object.entries(windowBuckets).map(([name,value],i)=><div className="bucket-row" key={name}><span className={`bucket-mark mark-${i}`}/><span>{name}</span><div><i style={{width:`${Math.min(100,value/Math.max(1,windowTotal)*100)}%`}}/></div><b>{value}</b><small>{windowTotal?Math.round(value/windowTotal*100):0}%</small></div>)}</div><div className="invariant-line"><span>Σ buckets</span><b>{bucketTotal}</b><span>≟</span><span>window total</span><b>{windowTotal}</b><strong className={coherent?'good':'bad'}>{coherent?'PASS':'MISMATCH'}</strong></div><div id="snapshots" className="snapshot-strip"><div className="stream-panel-head"><div><h2>有限快照</h2><p>每 4 个已接受事件保留一份</p></div><span className="snap-count">{state.snapshots.length} retained</span></div><div className="snapshot-cards">{state.snapshots.slice(-4).map((snapshot)=><div key={snapshot.offset} className={snapshot.offset===8&&faultVisible?'snapshot-card fault':'snapshot-card'}><span>offset {snapshot.offset.toString().padStart(3,'0')}</span><b>{snapshot.offset===0?'baseline':`event ${snapshot.offset}`}</b><small>sum {snapshot.total}</small></div>)}</div></div></section>
          <section id="events" className="stream-panel event-panel"><div className="stream-panel-head"><div><h2>到达事件</h2><p>事件时间与到达顺序分开显示</p></div><span className="stream-count">{state.accepted.length} accepted</span></div><div className="event-table"><div className="event-row event-head"><span>ID</span><span>EVENT TIME</span><span>ARRIVAL</span><span>BUCKET</span><span>VALUE</span></div>{state.accepted.slice(-7).reverse().map((event,i)=><div className="event-row" key={`${event.id}-${i}`}><span>{event.id}</span><span>{event.minute}:00</span><span>{event.arrivalMinute ?? event.minute}:00</span><span>{event.bucket}</span><b>+{event.amount}</b></div>)}</div><div className="event-actions"><button onClick={()=>addEvent({...streamFixture[4],id:'evt-105'})}><ArrowDownWideNarrow size={13}/>重发重复 ID</button><button onClick={()=>addEvent({id:`evt-late-${arrivalClock}`,minute:state.watermark-5,bucket:'west',amount:4})}><Clock3 size={13}/>注入迟到事件</button></div></section>
          <section id="invariants" className="stream-panel invariant-panel"><div className="stream-panel-head"><div><h2>不变量与诊断</h2><p>诊断只使用相邻快照与当前差值</p></div>{faultVisible?<span className="warning-chip"><AlertTriangle size={12}/>ANOMALY</span>:<span className="healthy-chip"><CircleCheck size={12}/>HEALTHY</span>}</div><div className="equation"><div><small>expected</small><b>total = Σ buckets</b></div><span>↔</span><div><small>observed</small><b>{state.total} = {bucketTotal}</b></div></div>{faultVisible?<div className="diagnosis"><div className="range-line"><span>问题发生区间</span><b>offset 004 — 008</b></div><div className="range-track"><i/><b/><i/></div><p>区间由最后一份一致快照与首份异常快照界定。当前状态仍持续更新，未要求暂停或重放上游。</p></div>:<div className="healthy-note">暂未发现统计差异。继续接收事件以检查窗口与分桶约束。</div>}<label className="fault-toggle"><input type="checkbox" checked={inject} onChange={e=>setInject(e.target.checked)}/>显示诊断演示标记</label></section>
          <section id="diagnostics" className="stream-panel report-panel"><div className="stream-panel-head"><div><h2>运行摘要</h2><p>本地确定性事件夹具</p></div><SlidersHorizontal size={15} color="#718176"/></div><div className="report-stats"><div><span>watermark</span><b>{state.watermark}:00</b></div><div><span>late policy</span><b>{policies.late}</b></div><div><span>duplicate policy</span><b>{policies.duplicates}</b></div><div><span>ordering</span><b>{policies.ordering}</b></div></div><div className="report-note">策略改变后新事件按当前规则处理，已接受状态不会自动回滚。</div></section></div>
        <footer className="stream-footer"><span>live fixture / arrival clock {arrivalClock}:00</span><span>{state.accepted.length} accepted · {state.dropped.length} dropped</span></footer>
      </section>
    </div>
  </main>
}
