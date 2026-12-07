import type {Mirror,Vec3,Viewpoint} from '../../../shared/document'
import {add,cross,normalized,scale} from '../../../shared/vector'
export function camera(mirror:Mirror,view:Viewpoint) {
 const angle=view.azimuth*Math.PI/180
 const eye={x:Math.sin(angle)*view.distance,y:-Math.cos(angle)*view.distance,z:view.height}
 const target={x:0,y:0,z:mirror.height*.46}
 const forward=normalized(add(target,scale(eye,-1)))
 const right=normalized(cross(forward,{x:0,y:0,z:1}))
 const up=cross(right,forward)
 return {eye,forward,right,up}
}
export function screenRay(x:number,y:number,width:number,height:number,mirror:Mirror,view:Viewpoint):{eye:Vec3;direction:Vec3} {
 const basis=camera(mirror,view)
 const zoom=.20
 const horizontal=(x/width-.5)*2*zoom*width/height
 const vertical=(.5-y/height)*2*zoom
 return {eye:basis.eye,direction:normalized(add(basis.forward,add(scale(basis.right,horizontal),scale(basis.up,vertical))))}
}
