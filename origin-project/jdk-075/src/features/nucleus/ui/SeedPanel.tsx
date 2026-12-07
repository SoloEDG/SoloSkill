import type {Seed} from '../../../shared/document'
export function SeedPanel({seed,change}:{seed:Seed;change:(seed:Seed)=>void}) {
  return <section className="seed"><h2>晶核设置</h2>
    <label>初始晶核<select value={seed.shape} aria-label="初始晶核" onChange={e=>change({...seed,shape:e.target.value as Seed['shape']})}>
      <option value="hexagon">六角晶核</option><option value="needle">短针晶核</option>
    </select></label>
    <label>晶轴偏转 <b>{seed.rotation}°</b><input aria-label="晶轴偏转" type="range" min="0" max="60" step="5" value={seed.rotation} onChange={e=>change({...seed,rotation:+e.target.value})}/></label>
    <label>微扰编号<input aria-label="微扰编号" type="number" min="1" max="99" value={seed.noise} onChange={e=>change({...seed,noise:Math.max(1,Math.min(99,+e.target.value||1))})}/></label>
    <small>调整晶核将开始新的实验，当前形态自动存档。</small>
  </section>
}
