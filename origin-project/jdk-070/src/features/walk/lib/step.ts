import type {Facing,Lane,Move,Pose} from '../../../shared/document'
export function propose(pose:Pose, move:Move, columns:number):{to:Pose;seam:boolean;message:string} {
  if(move==='mail') return {to:pose,seam:false,message:''}
  if(move==='left'||move==='right'){
    const lane=pose.lane+pose.facing*(move==='left'?-1:1)
    return Math.abs(lane)>1
      ? {to:pose,seam:false,message:'已经到达环带边缘'}
      : {to:{...pose,lane:lane as Lane},seam:false,message:''}
  }
  const next=pose.column+(move==='forward'?1:-1)
  const seam=next<0||next===columns
  return {
    to:{column:(next+columns)%columns,lane:(seam?-pose.lane:pose.lane) as Lane,facing:(seam?-pose.facing:pose.facing) as Facing},
    seam,message:'',
  }
}
