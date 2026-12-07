import {slices} from '../model/level'
export function SliceSelector({current,preview,onPreview}:{current:number;preview:number;onPreview:(index:number)=>void}) {
  return <section className="sliceSelect"><h2>第四维 · W</h2>
    <div className="sliceTabs">{Array.from({length:slices},(_,index)=><button key={index} aria-pressed={preview===index} onClick={()=>onPreview(index)}>
      <span>W = {index}</span><small>{current===index?'邮差所在':'观察切片'}</small>
    </button>)}</div>
  </section>
}
