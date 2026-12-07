import type {Turnstile} from '../../../shared/document'
export function gateStatus(gate:Turnstile,delivered:string[]) {
  return gate.key&&!delivered.includes(gate.key)?'待投 '+gate.key:'准许翻面顺行'
}
