import type {Viewpoint} from '../../../shared/document'
export function describeView(view:Viewpoint) {
 const elevation=Math.atan2(view.height,view.distance)*180/Math.PI
 return {elevation:elevation.toFixed(1)+'°',side:view.azimuth===0?'正前方':Math.abs(view.azimuth)+'° '+(view.azimuth<0?'左侧':'右侧')}
}
