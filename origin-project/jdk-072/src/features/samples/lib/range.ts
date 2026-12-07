import type {Timber} from '../../../shared/document'
export function ringYear(sample:Timber,index:number) {
  return sample.start + index + sample.missingAfter.filter(after=>after<index).length
}
export function yearSpan(sample:Timber) {
  return [sample.start,ringYear(sample,sample.rings.length-1)] as const
}
export function readableCount(sample:Timber) {
  return sample.rings.filter(ring=>!ring.damage).length
}
