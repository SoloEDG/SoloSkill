import type {Weather} from '../../../shared/document'
export const initialWeather:Weather={direction:90,strength:.4}
export function windName(direction:number) {
  const names=['北','东北','东','东南','南','西南','西','西北']
  return names[Math.round(direction/45)%8]
}
export const flightSpeed=160
