import { useCallback,useState } from 'react';
import type { Session } from '../shared/types';
import { key } from '../shared/grid';
import { gateSolids,switchGate } from '../features/gates';
import { transport } from '../features/grains';
import { rotate,directionName,useClock } from '../features/gravity';
import { loadLevel,evaluate } from '../features/goals';

function initial(id:number):Session {
  const level=loadLevel(id);
  return {level,grains:level.grains,gates:level.gates,gravity:'down',tick:0,moved:0,running:false,solved:false,history:[{tick:0,text:'初始投料完成'}]};
}
function record(session:Session,text:string):Session {
  return {...session,history:[{tick:session.tick,text},...session.history].slice(0,100)};
}
export function useHourglass() {
  const [session,setSession]=useState(()=>initial(1));
  const [speed,setSpeed]=useState(2);
  const [notice,setNotice]=useState('先打开两侧闸门，再开始流动。');
  const step=useCallback(()=>{
    setSession(s=>{
      const solid=new Set([...s.level.walls,...gateSolids(s.gates)].map(key));
      const moved=transport(s.grains,solid,s.gravity,s.tick);
      const next={...s,...moved,tick:s.tick+1};
      return {...next,solved:s.solved&&evaluate(next).success};
    });
  },[]);
  useClock(session.running,speed,step);
  function turn(amount:number) {
    setSession(s=>{
      const gravity=rotate(s.gravity,amount);
      setNotice('重力已切换'+directionName[gravity]+'，计量仓可能回流。');
      return record({...s,gravity,solved:false},'重力'+directionName[gravity]);
    });
  }
  function toggleGate(id:string) {
    setSession(s=>{
      const switched=switchGate(s.gates,id,s.grains);
      setNotice(switched.notice);
      return record({...s,gates:switched.gates,solved:false},switched.notice);
    });
  }
  function verify() {
    const result=evaluate(session);
    const message=result.success?'本关目标已完成':!result.contents?'计量未达标，请查看数量或异色混入。':'封存关卡需要关闭两侧闸门。';
    setNotice(message);
    setSession(s=>record({...s,solved:result.success,running:result.success?false:s.running},message));
  }
  function change(id:number) {setSession(initial(id));setNotice('图纸已切换，请重新安排闸门和方向。');}
  return {session,speed,setSpeed,step,turn,toggleGate,verify,change,notice,
    toggle:()=>setSession(s=>({...s,running:!s.running})),
    reset:()=>{setSession(initial(session.level.id));setNotice('已重置初始颗粒、重力和闸门。');}};
}
