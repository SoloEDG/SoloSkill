import type {Mailbox, Pose, Turnstile} from '../../../shared/document'
export const columns = 12
export const budget = 18
export const depot: Pose = {column:10,lane:1,facing:1}
export const boxes: Mailbox[] = [
  {id:'A',name:'风屋',column:2,lane:-1,facing:-1,color:'#ffe395'},
  {id:'B',name:'灯塔',column:5,lane:0,facing:-1,color:'#ffb9df'},
  {id:'C',name:'礁站',column:9,lane:1,facing:-1,color:'#aef4ed'},
]
export const gates: Turnstile[] = [
  {id:'G1',name:'风闸',from:3,to:4,lane:-1,facing:-1,key:'A'},
  {id:'G2',name:'灯闸',from:7,to:8,lane:1,facing:-1,key:'B'}
]
