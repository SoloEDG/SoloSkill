import type {Vec3} from './document'
export const add=(a:Vec3,b:Vec3):Vec3=>({x:a.x+b.x,y:a.y+b.y,z:a.z+b.z})
export const scale=(a:Vec3,k:number):Vec3=>({x:a.x*k,y:a.y*k,z:a.z*k})
export const dot=(a:Vec3,b:Vec3)=>a.x*b.x+a.y*b.y+a.z*b.z
export function normalized(a:Vec3):Vec3 {
 const length=Math.sqrt(dot(a,a))
 return scale(a,1/length)
}
export function cross(a:Vec3,b:Vec3):Vec3 {
 return {x:a.y*b.z-a.z*b.y,y:a.z*b.x-a.x*b.z,z:a.x*b.y-a.y*b.x}
}
