import type {Mailbox,Pose} from '../../../shared/document'
export function deliver(boxes:Mailbox[],pose:Pose,delivered:string[]) {
  const box=boxes.find(b=>b.column===pose.column&&b.lane===pose.lane)
  if(!box) return {delivered,message:'这里没有邮筒'}
  if(box.facing!==pose.facing) return {delivered,message:'需从翻面一侧投递'}
  if(delivered.includes(box.id)) return {delivered,message:'这封信已经送达'}
  return {delivered:[...delivered,box.id],message:'已投递 · '+box.name}
}
