export const honeyTarget=75
export function colonyStatus(honey:number,remaining:number,hasFlight:boolean) {
  if(honey>=honeyTarget)return '越冬储备已达成'
  if(remaining===0&&!hasFlight)return '本轮花源采尽'
  return '积累越冬储备'
}
