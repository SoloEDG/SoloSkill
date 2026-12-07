import type {Colony} from '../../../shared/document'
export function canAfford(state:Colony,cost:number) {
  return !state.flight&&state.honey>=cost
}
export function remainingNectar(state:Colony) {
  return state.flowers.reduce((total,flower)=>total+flower.nectar,0)
}
