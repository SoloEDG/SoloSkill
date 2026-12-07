import type {Mirror,Vec3} from '../../../shared/document'
import {add,dot,normalized,scale} from '../../../shared/vector'
export function intersectMirror(origin:Vec3,direction:Vec3,mirror:Mirror) {
 const relative={x:origin.x-mirror.x,y:origin.y-mirror.y,z:origin.z}
 const slope=mirror.kind==='cone'?mirror.radius/mirror.height:0
 const radius=mirror.radius-slope*relative.z
 const a=direction.x**2+direction.y**2-(slope*direction.z)**2
 const b=2*(relative.x*direction.x+relative.y*direction.y+radius*slope*direction.z)
 const c=relative.x**2+relative.y**2-radius**2
 const discriminant=b*b-4*a*c
 if(discriminant<0||Math.abs(a)<1e-10)return null
 const roots=[(-b-Math.sqrt(discriminant))/(2*a),(-b+Math.sqrt(discriminant))/(2*a)].sort((x,y)=>x-y)
 for(const t of roots){
  if(t<=0)continue
  const point=add(origin,scale(direction,t))
  if(point.z<=.5||point.z>=mirror.height)continue
  const localRadius=mirror.radius-slope*point.z
  const normal=normalized({x:point.x-mirror.x,y:point.y-mirror.y,z:slope*localRadius})
  if(dot(direction,normal)>=0)continue
  const top=(mirror.height-origin.z)/direction.z
  if(mirror.kind==='cylinder'&&top>0&&top<t){
   const cap=add(relative,scale(direction,top))
   if(Math.hypot(cap.x,cap.y)<mirror.radius)return null
  }
  return {point,normal}
 }
 return null
}
