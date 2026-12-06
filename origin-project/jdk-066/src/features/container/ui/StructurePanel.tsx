import type { Level } from '../../../shared/types';
export function StructurePanel({level,levelId,change}:{level:Level;levelId:number;change:(id:number)=>void}) {
  return <section className="panel"><h2>容器结构</h2><label>机关图纸<select value={levelId} onChange={e=>change(+e.target.value)}><option value="1">双仓分流</option><option value="2">倾转再分配</option><option value="3">封存回流</option></select></label><p>{level.story}</p>
    <div className="legend"><span><i className="coral"/>珊瑚砂</span><span><i className="blue"/>蓝砂</span><span><i className="wall"/>隔板</span></div>
    <small>容器内颗粒总量固定，切换图纸会重置本关。</small>
  </section>;
}
