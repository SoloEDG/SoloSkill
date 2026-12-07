import {SeedPanel} from '../features/nucleus'
import {EnvironmentPanel} from '../features/environment'
import {CrystalCanvas,metrics} from '../features/growth'
import {LocalPanel} from '../features/observer'
import {ComparisonPanel} from '../features/comparison'
import {useLaboratory} from './useLaboratory'
export function Workspace() {
  const run=useLaboratory()
  const {experiment}=run
  const stats=metrics(experiment.crystal)
  return <main>
    <header className="mast"><div><small>CRYSTAL GROWTH / 雪花晶体生长实验室</small><h1>六出</h1></div><span>{experiment.name} · {experiment.seed.shape==='hexagon'?'六角':'短针'}晶核</span></header>
    <div className="workspace"><aside><SeedPanel seed={experiment.seed} change={run.seed}/><EnvironmentPanel value={experiment.environment} change={run.environment}/></aside>
      <section className="growth"><div className="sectionHead"><h2>晶枝生长</h2><label className="vaporToggle"><input type="checkbox" checked={run.showVapor} onChange={e=>run.setShowVapor(e.target.checked)}/>显示水汽</label></div>
        <CrystalCanvas state={experiment.crystal} selected={run.selected} select={run.setSelected} showVapor={run.showVapor}/>
        <div className="growthBar"><strong data-testid="tick">{experiment.crystal.tick} 步</strong><span data-testid="cells">{stats.count} 晶格</span><span>半径 {stats.reach.toFixed(1)} 格</span></div>
        <div className="transport"><button className="primary" disabled={run.bounded} onClick={run.toggle}>{run.running?'暂停生长':'开始生长'}</button><button disabled={run.bounded||run.running} onClick={()=>run.step(120)}>推进 120 步</button></div>
        <p className="modelNote">{run.bounded?'已到达观测边界，可保存后开始同核对照。':'定性六角格生长模型 · 点击晶体查看局部'}</p>
      </section>
      <aside><LocalPanel state={experiment.crystal} selected={run.selected}/><section className="stages"><h2>环境阶段</h2><ol>{experiment.history.map(stage=><li key={stage.tick}><b>第 {stage.tick} 步</b><span>{stage.temperature} °C · {stage.humidity}%</span></li>)}</ol></section></aside>
    </div>
    <ComparisonPanel records={run.records} experiment={experiment} chosen={run.chosen} choose={run.choose} save={run.save} fork={run.fork} exportData={run.exportData}/>
  </main>
}
