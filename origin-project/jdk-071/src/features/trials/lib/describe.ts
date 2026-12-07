import type {Trial} from '../../../shared/document'
import {classify} from '../../analysis'
export function describe(trial:Trial) {
  return trial.pendulums.length+' 台 · '+trial.platform.mass.toFixed(1)+' kg · '+trial.time.toFixed(1)+' s · '+classify(trial.samples,trial.pendulums.map(p=>p.id))
}
