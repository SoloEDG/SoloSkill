import type {Flower} from '../../../shared/document'
import {location,separation} from '../../../shared/geometry'
export function locateFlower(flowers:Flower[],bearing:number,distance:number) {
  const target=location(bearing,distance)
  return flowers.find(f=>separation(target,location(f.bearing,f.distance))<=75)
}
export function harvest(flower:Flower) {
  const amount=Math.min(18,flower.nectar)
  return {flower:{...flower,nectar:flower.nectar-amount,verified:true},amount}
}
