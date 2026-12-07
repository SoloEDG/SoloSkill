import type {Colony,Flower} from '../../../shared/document'
import {makeDance} from '../../dance'
import {sunAt} from '../lib/time'
export const initialFlowers:Flower[] = [
  {id:'lavender',name:'薰衣草坡',bearing:60,distance:600,nectar:36,capacity:36,color:'#9f7baa',verified:false},
  {id:'clover',name:'三叶草甸',bearing:225,distance:800,nectar:45,capacity:45,color:'#dd8f9a',verified:false},
  {id:'sunflower',name:'向日葵田',bearing:315,distance:450,nectar:30,capacity:30,color:'#d9ac31',verified:false},
]
export function initialColony():Colony {
  return {time:0,honey:36,flowers:initialFlowers.map(f=>({...f})),
    dances:initialFlowers.map((f,i)=>makeDance(f,0,sunAt(0),i+1,18)),
    flight:null,nextDance:4,logs:[{at:0,text:'三只侦察蜂已返巢。解读舞蹈，派出采集蜂验证花源。'}]}
}
