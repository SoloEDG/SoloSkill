import {Setup} from '../features/pendulums'
import {PlatformSettings} from '../features/platform'
import {RigView} from '../features/simulation'
import {PhasePlot} from '../features/analysis'
import {TrialList} from '../features/trials'
import {useExperiment} from './useExperiment'
export function Workspace() {
  const run=useExperiment()
  return <main>
    <header className="mast"><div><small>力学实验 / COUPLED OSCILLATORS</small><h1>同频摆室</h1></div>
      <div className="transport"><button className="primary" onClick={run.toggle}>{run.running?'暂停模拟':run.frame.time?'继续模拟':'运行模拟'}</button><button onClick={run.reset}>回到起相</button></div>
    </header>
    <div className="workspace"><div className="measures">
      <RigView frame={run.frame} items={run.items}/>
      <PhasePlot samples={run.samples} items={run.items} reference={run.selected===null?null:run.trials[run.selected]}/>
    </div><aside><Setup items={run.items} running={run.running} onChange={run.edit} add={run.add} remove={run.remove}/>
      <PlatformSettings platform={run.platform} onChange={run.base}/>
      <TrialList trials={run.trials} selected={run.selected} select={run.select} save={run.save} canSave={run.samples.length>1}/>
    </aside></div>
  </main>
}
