export const margin=48
export const exportSide=816
export function rulerMarks(mm:number,pixels:number) {
 const unit=pixels/mm
 return Array.from({length:Math.floor(mm/20)+1},(_,index)=>({mm:index*20,pixel:index*20*unit}))
}
