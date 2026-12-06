import {ScanLine,Plus,Trash2} from 'lucide-react';
import type {Reading,Setting} from '../../../shared/document';
import {SYMBOLS} from '../../../shared/document';
import {useState} from 'react';
export function MarkPanel({readings,setting,add,remove}:{readings:Reading[];setting:Setting;add:(s:string)=>void;remove:(id:string)=>void}) {
  const [symbol,setSymbol]=useState<string>(SYMBOLS[0]);
  return <section className="panel"><h2><ScanLine size={16}/> 文字标注</h2>
    <p className="hint">拖框圈住残墨，选择你辨认出的字。</p>
    <div className="mark-entry"><label>释读<select aria-label="释读符号" value={symbol} onChange={e=>setSymbol(e.target.value)}>{SYMBOLS.map(s=><option key={s}>{s}</option>)}</select></label><button className="primary" disabled={!setting.region} onClick={()=>add(symbol)}><Plus size={16}/>记入证据</button></div>
    <div className="marks">{readings.length===0?<p className="empty">此页尚无标注</p>:readings.map(r=><div key={r.id} className={r.valid?'valid':'uncertain'}><strong>{r.symbol}</strong><span><b>{r.valid?'读法已支持':'待核对'}</b><small>{r.reason}</small></span><button className="icon" aria-label={'删除标注'+r.symbol} onClick={()=>remove(r.id)}><Trash2 size={14}/></button></div>)}</div>
  </section>;
}
