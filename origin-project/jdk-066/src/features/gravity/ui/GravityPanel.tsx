import type { Direction } from '../../../shared/types';
import { arrows,directionName } from '../lib/rotation';
export function GravityPanel({gravity,turn,running,toggle,step,speed,setSpeed}:{gravity:Direction;turn:(delta:number)=>void;running:boolean;toggle:()=>void;step:()=>void;speed:number;setSpeed:(n:number)=>void}) {
  return <section className="panel"><h2>重力切换</h2><div className="gravity-dial"><span>{arrows[gravity]}</span><strong>{directionName[gravity]}</strong></div>
    <div className="pair"><button aria-label="重力顺时针转向" onClick={()=>turn(-1)}>顺转 90°</button><button aria-label="重力逆时针转向" onClick={()=>turn(1)}>逆转 90°</button></div>
    <div className="pair"><button className="primary" onClick={toggle}>{running?'暂停流动':'开始流动'}</button><button disabled={running} onClick={step}>推进一拍</button></div>
    <label>播放速度<select value={speed} onChange={e=>setSpeed(+e.target.value)}><option value="1">1 倍</option><option value="2">2 倍</option><option value="4">4 倍</option></select></label>
  </section>;
}
