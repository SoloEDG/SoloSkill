export function normalize(angle: number) {
  return ((angle % 360) + 360) % 360
}
export function location(bearing: number, distance: number) {
  const radians = bearing * Math.PI / 180
  return {x: Math.sin(radians) * distance, y: -Math.cos(radians) * distance}
}
export function separation(a: {x:number;y:number}, b:{x:number;y:number}) {
  return Math.hypot(a.x-b.x,a.y-b.y)
}
