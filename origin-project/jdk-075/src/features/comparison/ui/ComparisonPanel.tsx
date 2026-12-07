import type {Experiment,Record} from '../../../shared/document'
import {CrystalCanvas} from '../../growth'
export function ComparisonPanel({records,experiment,chosen,choose,save,fork,exportData}:{records:Record[];experiment:Experiment;chosen:number|null;choose:(index:number|null)=>void;save:()=>void;fork:()=>void;exportData:()=>void}) {
  const reference=chosen===null?null:records[chosen]
  return <section className="comparison"><div className="sectionHead"><h2>实验对比</h2><div><button onClick={save}>保存形态</button><button onClick={fork}>同核新实验</button><button onClick={exportData}>下载记录</button></div></div>
    <div className="records">{records.length?records.map((record,index)=><button key={record.name} aria-pressed={chosen===index} onClick={()=>choose(chosen===index?null:index)}>{record.name} · {record.experiment.crystal.tick} 步 · {record.cells} 格</button>):<p>保存形态后，从同一晶核开始另一组环境试验。</p>}</div>
    {reference&&<div className="sideBySide"><div><h3>{reference.name} · {reference.experiment.name}</h3><CrystalCanvas state={reference.experiment.crystal} selected={null} select={()=>{}} showVapor={false}/></div>
      <div><h3>当前 · {experiment.name}</h3><CrystalCanvas state={experiment.crystal} selected={null} select={()=>{}} showVapor={false}/></div></div>}
  </section>
}
