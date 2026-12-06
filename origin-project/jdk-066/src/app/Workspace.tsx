import { StructurePanel } from '../features/container';
import { GrainView,FlowMeter } from '../features/grains';
import { GravityPanel } from '../features/gravity';
import { GatePanel } from '../features/gates';
import { GoalPanel } from '../features/goals';
import { useHourglass } from './useHourglass';

export function Workspace() {
  const m=useHourglass(),s=m.session;
  return <main><header className="masthead"><div><span>GRAVITY / GRAIN / GATE</span><h1>砂向 <small>重力沙漏机关</small></h1></div><p>转动重力，让每一粒落在该去的地方。</p></header>
    <div className="workbench"><aside><StructurePanel level={s.level} levelId={s.level.id} change={m.change}/><GravityPanel {...m} gravity={s.gravity} running={s.running}/><GatePanel gates={s.gates} toggle={m.toggleGate}/></aside>
      <section className="chamber"><header><h2>{s.level.name}</h2><span>有限二维容器</span></header><GrainView session={s}/><FlowMeter grains={s.grains} moved={s.moved} tick={s.tick}/><p role="status">{m.notice}</p></section>
      <aside><GoalPanel session={s} reset={m.reset} verify={m.verify}/><section className="panel notes"><h2>试验提示</h2><p>先看颗粒实际经过闸口的方向。计量只统计仓内当前的颗粒。</p><p>堆积停住时，转向可以重新疏通；开闸后的砂也可能倒流。</p></section></aside>
    </div>
  </main>;
}
