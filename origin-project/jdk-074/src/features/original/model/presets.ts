import type {Drawing} from '../../../shared/document'
export const presetLabels={orbit:'同心轨道',bird:'飞鸟',type:'镜 / MIRROR'}
export const initialDrawing:Drawing={preset:'orbit',strokes:[]}
export const inks=['#176a7c','#e9694b','#242c4c','#8c5fb0']
export function choosePreset(drawing:Drawing,preset:Drawing['preset']):Drawing {
 return {...drawing,preset,strokes:[]}
}
