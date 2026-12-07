import type {Timber} from '../../../shared/document'
import {clamp} from '../../../shared/numbers'
export function placeSample(sample:Timber,start:number):Timber {
  if(sample.fixed||!Number.isFinite(start))return sample
  return {...sample,start:clamp(Math.round(start),1170,1208)}
}
export const firstYear=1170
export const lastYear=1249
