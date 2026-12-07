import type {Crystal} from '../../../shared/document'
import {cells} from '../../nucleus'
export function details(crystal:Crystal,id:number) {
  const {q,r,neighbors}=cells[id]
  const connected=neighbors.filter(index=>crystal.frozen[index]).length
  return {q,r,connected,vapor:crystal.vapor[id],deposit:crystal.deposit[id],frozen:!!crystal.frozen[id],birth:crystal.birth[id]}
}
