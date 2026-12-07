import type {Move} from '../../../shared/world'
export const commands:[string,string,Move][]=[
  ['X−','左移',{axis:'x',direction:-1}],['X+','右移',{axis:'x',direction:1}],
  ['Y−','向前',{axis:'y',direction:-1}],['Y+','向后',{axis:'y',direction:1}],
  ['Z−','下层',{axis:'z',direction:-1}],['Z+','上层',{axis:'z',direction:1}],
  ['W−','前一切片',{axis:'w',direction:-1}],['W+','后一切片',{axis:'w',direction:1}]
]
const keys=['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','q','e','a','d']
export const keyMoves=Object.fromEntries(keys.map((key,i)=>[key,commands[i][2]])) as Record<string,Move|undefined>
