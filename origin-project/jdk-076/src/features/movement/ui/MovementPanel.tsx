import type {Move,World} from '../../../shared/world'
import {commands} from '../model/inputs'
export function MovementPanel({world,move,interact,disabled}:{world:World;move:(move:Move)=>void;interact:()=>void;disabled:boolean}) {
  return <section className="movement"><div className="sectionHead"><h2>坐标移动</h2><output data-testid="position">{world.player.x}, {world.player.y}, {world.player.z}, {world.player.w}</output></div>
    <div className="moveButtons">{commands.map(([label,name,command])=><button key={label} disabled={disabled} aria-label={name} onClick={()=>move(command)}>{label}</button>)}</div>
    <button className="action" onClick={interact} disabled={disabled}>互动 / 取放邮匣</button>
    <p>{world.holding?'正在携带邮匣':'方向键 X/Y · Q/E Z · A/D W'}</p>
  </section>
}
