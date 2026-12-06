import {GitBranch,Download} from 'lucide-react';
import type {Folio,Reading,Setting} from '../../../shared/document';
import {inferOrder} from '../lib/order';
import {saveEvidence} from '../model/record';
import {ClueGraph} from './ClueGraph';
export function DeductionPanel({readings,folios,settings}:{readings:Reading[];folios:Folio[];settings:Record<string,Setting>}) {
  const result=inferOrder(readings,folios);
  const title=(id:string)=>folios.find(f=>f.id===id)!.title.replace('残页 ','');
  return <section className="deduction panel"><header><h2><GitBranch size={16}/> 线索推演</h2><button className="quiet" onClick={()=>saveEvidence(readings,settings)}><Download size={15}/>下载证据</button></header>
    <div className="deduction-content"><ClueGraph readings={readings} links={result.links}/><div className="order"><span>仍可成立的残页顺序</span><strong data-testid="order-count">{result.options.length===1?'唯一顺序':result.options.length+' 种候选'}</strong><p>{result.options.length===1?result.options[0].map(title).join(' → '):'在不同光谱中辨认三个残字，逐步排除顺序。'}</p></div></div>
  </section>;
}
