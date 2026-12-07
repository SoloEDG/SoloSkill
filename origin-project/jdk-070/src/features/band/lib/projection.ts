export type Point = {x:number;y:number;z:number}
export function project(column:number, cross:number, count:number, angle:number):Point {
  const u = column * 2 * Math.PI / count
  const radius = 2.12 + cross * Math.cos(u / 2)
  const x = radius * Math.cos(u)
  const y = radius * Math.sin(u)
  const z = cross * Math.sin(u / 2)
  const side = x * Math.cos(angle) - y * Math.sin(angle)
  const depth = x * Math.sin(angle) + y * Math.cos(angle)
  return {x:440 + side*122, y:247 + depth*59 - z*125, z:depth+z*0.35}
}
