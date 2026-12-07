import type {Experiment,Record} from '../../../shared/document'
import {metrics} from '../../growth'
export function capture(experiment:Experiment,number:number):Record {
  return {
    name:'记录 '+String(number).padStart(2,'0'),
    experiment,
    cells:metrics(experiment.crystal).count
  }
}
