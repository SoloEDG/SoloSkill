import type {Hit,Mirror,Viewpoint} from '../../../shared/document'
import {add,dot,scale} from '../../../shared/vector'
import {intersectMirror} from '../../mirror'
import {screenRay} from '../../viewpoint'
export function trace(x:number,y:number,width:number,height:number,mirror:Mirror,view:Viewpoint):Hit|null {
 const {eye,direction}=screenRay(x,y,width,height,mirror,view)
 const hit=intersectMirror(eye,direction,mirror)
 if(!hit)return null
 const reflection=add(direction,scale(hit.normal,-2*dot(direction,hit.normal)))
 if(reflection.z>=-.0001)return {...hit,paper:null}
 const t=-hit.point.z/reflection.z
 const paper=add(hit.point,scale(reflection,t))
 const radial=Math.hypot(paper.x-mirror.x,paper.y-mirror.y)
 return {...hit,paper:radial>mirror.radius+.3?paper:null}
}
