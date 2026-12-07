import {normalize} from '../../../shared/geometry'
export function sunAt(time:number) {
  return normalize(40 + time * .75)
}
export function timeLabel(minutes:number) {
  const total=8*60+minutes
  const hour=Math.floor(total/60)
  const minute=Math.floor(total%60)
  return String(hour).padStart(2,'0')+':'+String(minute).padStart(2,'0')
}
