import type {Mirror} from '../../../shared/document'
export const defaultMirror:Mirror={kind:'cylinder',radius:27,height:110,x:0,y:0}
export const mirrorLimits={
 radius:{min:24,max:52,step:1},
 height:{min:70,max:140,step:2},
 x:{min:-35,max:35,step:1},
 y:{min:-30,max:30,step:1},
}
