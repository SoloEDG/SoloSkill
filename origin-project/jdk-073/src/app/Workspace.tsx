import {HivePanel,sunAt,timeLabel} from '../features/hive'
import {DancePanel} from '../features/dance'
import {FieldMap,NavigationPanel} from '../features/navigation'
import {FlightStatus,FlowerList} from '../features/foraging'
import {ResourcePanel,LogPanel,canAfford} from '../features/resources'
import {useColony} from './useColony'
export function Workspace() {
  const colony=useColony(),{state}=colony
  const selected=state.dances.find(d=>d.id===colony.selected)??state.dances[0]
  return <main>
    <header className="mast"><div><p>蜂巢田野站 / WAGGLE FIELD NOTES</p><h1>蜂语寻芳</h1></div><div className="date"><span>初夏 · 晴</span><b>{timeLabel(state.time)}</b></div></header>
    <div className="workspace"><aside className="leftColumn">
      <HivePanel dances={state.dances} selected={colony.selected} onSelect={colony.setSelected}/>
      <DancePanel dance={selected} onDecode={colony.decode}/>
    </aside><div className="centerColumn">
      <FieldMap state={state} bearing={colony.bearing} distance={colony.distance}/>
      <NavigationPanel bearing={colony.bearing} distance={colony.distance} setBearing={colony.setBearing} setDistance={colony.setDistance} weather={colony.weather} setWeather={colony.setWeather} plan={colony.plan} onDispatch={colony.dispatch} disabled={!canAfford(state,colony.plan.cost)}/>
      <FlightStatus flight={state.flight} running={colony.running} onToggle={colony.toggle} onStep={colony.step}/>
    </div><aside className="rightColumn">
      <ResourcePanel state={state} sun={sunAt(state.time)} wait={colony.wait} restart={colony.restart}/>
      <FlowerList flowers={state.flowers}/><LogPanel logs={state.logs}/>
    </aside></div>
  </main>
}
