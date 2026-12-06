import {Fingerprint} from 'lucide-react';
import {FolioHeader,FolioList} from '../features/browse';
import {BandPanel,ExposureKey} from '../features/spectra';
import {AlignPanel,Reader} from '../features/registration';
import {FusionPanel,MarkPanel} from '../features/annotation';
import {DeductionPanel} from '../features/deduction';
import {useArchive} from './useArchive';

export function Workspace() {
  const a=useArchive();
  return <main className="workspace"><header className="masthead"><div className="wordmark"><Fingerprint size={36}/><div><h1>余墨</h1><p>多光谱古卷探秘</p></div></div><span className="collection">残卷观察室<span>海行残录 · 三叶散页</span></span></header>
    <div className="archive-layout"><aside className="library"><FolioList folios={a.folios} selected={a.selected} readings={a.readings} choose={a.setSelected}/><div className="mission-note"><span>研究任务</span><p>辨认覆写下的三个残字，找回海行记的页序。</p><small>纸面上下十字可用于图像配准。</small></div></aside>
      <section className="observation"><FolioHeader folio={a.folio}/><Reader folio={a.folio} setting={a.setting} select={region=>a.update({region})}/><ExposureKey band={a.setting.band}/><FusionPanel setting={a.setting} mix={mix=>a.update({mix})} clear={()=>a.update({region:null})}/></section>
      <aside className="tools"><BandPanel value={a.setting.band} change={band=>a.update({band})}/><AlignPanel folio={a.folio} offset={a.setting.offset} band={a.setting.band} move={offset=>a.update({offset})}/><MarkPanel setting={a.setting} readings={a.readings.filter(r=>r.folio===a.selected)} add={a.add} remove={a.remove}/></aside>
      <DeductionPanel readings={a.readings} folios={a.folios} settings={a.settings}/>
    </div><footer>预设古卷为交互研究用的模拟样本 · 原始图像与释读证据分别保留</footer>
  </main>;
}
