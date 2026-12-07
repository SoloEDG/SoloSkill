import type {Viewpoint} from '../../../shared/document'
export const defaultView:Viewpoint={height:325,distance:310,azimuth:0}
export const viewLimits={
 height:{min:150,max:330,step:5,label:'观察高度'},
 distance:{min:300,max:520,step:10,label:'观察距离'},
 azimuth:{min:-35,max:35,step:1,label:'侧向角度'},
}
