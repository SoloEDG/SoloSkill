import {useState} from 'react'
import type {Archive,Timber} from '../shared/document'
import {catalog} from '../features/samples'
import {markDamage,setWidth,toggleMissing} from '../features/tracing'
import {allPairs} from '../features/comparison'
import {placeSample,judge} from '../features/chronology'
import {signature,snapshot} from '../features/evidence'
export function useTimbers() {
  const [samples,setSamples]=useState(catalog)
  const [selected,setSelected]=useState('B')
  const [index,setIndex]=useState(5)
  const [archives,setArchives]=useState<Archive[]>([])
  const sample=samples.find(s=>s.id===selected)!
  const pairs=allPairs(samples)
  const verdict=judge(samples,pairs)
  const update=(id:string,change:(sample:Timber)=>Timber)=>setSamples(old=>old.map(s=>s.id===id?change(s):s))
  return {samples,selected,index,sample,pairs,verdict,archives,current:signature(samples),
    select:(id:string)=>{setSelected(id);setIndex(0)},setIndex,
    place:(id:string,year:number)=>update(id,s=>placeSample(s,year)),
    damage:()=>update(selected,s=>markDamage(s,index)),
    missing:()=>update(selected,s=>toggleMissing(s,index)),
    width:(value:number,ringIndex=index)=>update(selected,s=>setWidth(s,ringIndex,value)),
    save:()=>setArchives(old=>[snapshot(samples,pairs,verdict,old.length+1),...old]),
    reset:()=>{setSamples(catalog());setSelected('B');setIndex(5)}
  }
}
