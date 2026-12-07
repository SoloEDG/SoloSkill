import {useMemo,useState} from 'react'
import type {Viewpoint} from '../shared/document'
import {initialDrawing,drawOriginal} from '../features/original'
import {defaultMirror} from '../features/mirror'
import {defaultView} from '../features/viewpoint'
import {buildMapping,makePaper,renderPreview} from '../features/mapping'
export function useStudio() {
 const [drawing,setDrawing]=useState(initialDrawing)
 const [mirror,setMirror]=useState(defaultMirror)
 const [view,setView]=useState(defaultView)
 const [locked,setLocked]=useState<Viewpoint|null>(null)
 const designView=locked??view
 const designMapping=useMemo(()=>buildMapping(mirror,designView),[mirror,designView])
 const mapping=useMemo(()=>locked&&view!==locked?buildMapping(mirror,view):designMapping,[locked,view,mirror,designMapping])
 const paper=useMemo(()=>{
  const source=document.createElement('canvas');source.width=300;source.height=300
  drawOriginal(source.getContext('2d')!,drawing)
  return makePaper(designMapping,source)
 },[designMapping,drawing])
 const preview=useMemo(()=>renderPreview(mapping,paper),[mapping,paper])
 return {drawing,setDrawing,mirror,setMirror,view,setView,designView,mapping,paper,preview,locked:!!locked,
 toggleLock:()=>setLocked(locked?null:view),
 reset:()=>{setDrawing(initialDrawing);setMirror(defaultMirror);setView(defaultView);setLocked(null)}}
}
