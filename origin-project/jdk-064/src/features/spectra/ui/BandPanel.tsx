import {Sun} from 'lucide-react';
import type {Band} from '../../../shared/document';
import {bands} from '../model/bands';
export function BandPanel({value,change}:{value:Band;change:(b:Band)=>void}) {
  return <section className="panel"><h2><Sun size={16}/> 光谱照明</h2><div className="bands">{bands.map(b=><button key={b.id} aria-pressed={b.id===value} onClick={()=>change(b.id)}><span className={'band-dot '+b.id}/><span><strong>{b.name}</strong><small>{b.wavelength}</small></span></button>)}</div><p className="hint">{bands.find(b=>b.id===value)!.description}</p></section>;
}
