import {SliceSelector} from '../features/map'
import {SliceView} from '../features/slice'
import {MovementPanel} from '../features/movement'
import {NetworkPanel} from '../features/mechanisms'
import {RoutePanel} from '../features/history'
import {useMission} from './useMission'
export function Workspace() {
  const run=useMission()
  return <main>
    <header className="mast"><div><small>FOUR-DIMENSIONAL DEPOT / 超立方体切片导航</small><h1>维隙</h1></div><button onClick={run.reset}>重开关卡</button></header>
    <div className="workspace"><div className="viewport">
      <SliceView w={run.w} frame={run.world}/>
      <div className="mission"><b role="status">{run.world.done?'邮匣已交付':run.event??'把邮匣送到 W = 2 的 ◎ 站'}</b><span>触点 1 在 W0 上层，触点 2 在 W1 下层。</span></div>
      <SliceSelector current={run.world.player.w} preview={run.w} onPreview={run.setPreview}/>
    </div><aside>
      <MovementPanel world={run.world} move={run.move} interact={run.interact} disabled={run.pointer!==null||run.world.done}/>
      <NetworkPanel frame={run.world}/>
    </aside></div>
    <RoutePanel history={run.history} pointer={run.pointer} setPointer={run.setPointer} playing={run.playing} toggle={run.playback} download={run.download}/>
  </main>
}
