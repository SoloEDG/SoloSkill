import type { Gate } from '../../../shared/types';
export function initialGates():Gate[] {
  return [
    {id:'A',label:'左漏斗',cells:[{x:12,y:18},{x:13,y:18}],open:false},
    {id:'B',label:'右漏斗',cells:[{x:30,y:18},{x:31,y:18}],open:false},
  ];
}
