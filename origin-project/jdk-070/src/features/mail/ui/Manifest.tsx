import type {Mailbox} from '../../../shared/document'
export function Manifest({boxes,delivered,post,disabled}:{boxes:Mailbox[];delivered:string[];post:()=>void;disabled:boolean}) {
  return <section className="manifest"><h2>配送清单 <span>{delivered.length} / {boxes.length}</span></h2>
    {boxes.map(b=><div className="letter" key={b.id} aria-label={b.name+(delivered.includes(b.id)?'已送达':'待投递')}>
      <strong style={{background:b.color}}>{delivered.includes(b.id)?'✓':b.id}</strong>
      <div>{b.name}<small>{String(b.column+1).padStart(2,'0')} 区 · {['外侧','中央','内侧'][b.lane+1]} · 翻面</small></div>
    </div>)}
    <button className="post" disabled={disabled} onClick={post}>投信 <kbd>空格</kbd></button>
  </section>
}
