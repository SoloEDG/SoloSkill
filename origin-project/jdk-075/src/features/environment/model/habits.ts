import type {Environment} from '../../../shared/document'
export function habit(temperature:number) {
  if(temperature>-7) return '针状偏好'
  if(temperature<-19) return '致密板状'
  return '六向分枝'
}
export const presets: {name:string;environment:Environment}[]=[
  {name:'分枝',environment:{temperature:-15,humidity:92}},
  {name:'薄板',environment:{temperature:-23,humidity:68}},
  {name:'针状',environment:{temperature:-5,humidity:86}}
]
