import type {Entry,World} from '../../../shared/world'
export function historyFrame(history:Entry[],pointer:number|null,initial:World) {
  if(pointer===0)return initial
  return history[(pointer??history.length)-1]?.frame??initial
}
export function pathCaption(entry:Entry,number:number) {
  const {x,y,z,w}=entry.frame.player
  return `${number}. ${entry.accepted?'':'受阻 · '}${entry.event} · (${x}, ${y}, ${z}, ${w})`
}
