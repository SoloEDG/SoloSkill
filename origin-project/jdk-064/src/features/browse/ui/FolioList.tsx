import {BookOpen,Check} from 'lucide-react';
import type {Folio,Reading} from '../../../shared/document';

export function FolioList({folios,selected,readings,choose}:{folios:Folio[];selected:string;readings:Reading[];choose:(s:string)=>void}) {
  return <section className="folio-list"><h2><BookOpen size={16}/> 古卷残页</h2>
    {folios.map((p,i)=><button key={p.id} aria-pressed={selected===p.id} onClick={()=>choose(p.id)}>
      <span className="mini-paper" aria-hidden="true"><i/><i/><i/><b>{['散','页','辑'][i]}</b></span>
      <span><strong>{p.title}</strong><small>{p.subtitle}</small></span>
      {readings.some(r=>r.folio===p.id&&r.valid)&&<Check size={16} aria-label="已取得有效符号"/>}
    </button>)}
  </section>;
}
