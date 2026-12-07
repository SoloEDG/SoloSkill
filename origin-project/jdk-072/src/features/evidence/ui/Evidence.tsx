import type {Archive} from '../../../shared/document'
import {downloadArchive} from '../lib/download'
export function Evidence({archives,current,save}:{archives:Archive[];current:string;save:()=>void}) {
  return <section className="evidence"><div className="sectionHead"><h2>证据档案</h2><button onClick={save}>封存当前证据</button></div>
    {!archives.length&&<p>保存一份当前排年与损伤解释，继续移动样本后仍可下载当时的记录。</p>}
    {archives.map(archive=><div className="archive" key={archive.id}><b>记录 {String(archive.id).padStart(2,'0')}</b><small>{archive.time} · {archive.signature===current?'与当前一致':'历史快照'}</small><button onClick={()=>downloadArchive(archive)}>下载证据</button></div>)}
  </section>
}
