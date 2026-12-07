import type {Dance,Flower} from '../../../shared/document'
import {normalize} from '../../../shared/geometry'
export function makeDance(flower:Flower,at:number,sun:number,id:number,yieldAmount:number):Dance {
  return {id,source:flower.id,at,sun,
    angle:normalize(flower.bearing-sun),
    duration:flower.distance/500,
    yield:yieldAmount}
}
