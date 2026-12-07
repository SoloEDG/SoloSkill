export function routeStatus(delivered:number,total:number,spent:number,budget:number) {
  if(delivered===total) return '邮路完成'
  if(spent>=budget) return '步数用尽'
  return '配送中'
}
