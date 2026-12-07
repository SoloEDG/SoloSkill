import type {Cell} from '../../../shared/document'
export const radius=28
export const directions=[[1,0],[0,1],[-1,1],[-1,0],[0,-1],[1,-1]]
export const cells:Cell[]=[]
const indices=new Map<string,number>()
for(let q=-radius;q<=radius;q++) {
  for(let r=-radius;r<=radius;r++) {
    const distance=Math.max(Math.abs(q),Math.abs(r),Math.abs(q+r))
    if(distance<=radius) {
      indices.set(q+','+r,cells.length)
      cells.push({q,r,neighbors:[],edge:distance===radius})
    }
  }
}
for(const cell of cells) {
  cell.neighbors=directions.map(([dq,dr])=>indices.get((cell.q+dq)+','+(cell.r+dr))).filter((id):id is number=>id!==undefined)
}
export const center=indices.get('0,0')!
export const indexOf=(q:number,r:number)=>indices.get(q+','+r)
