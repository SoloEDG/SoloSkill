import type {Experiment,Record} from '../../../shared/document'
export function download(records:Record[],current:Experiment) {
  const serialize=(experiment:Experiment)=>({
    ...experiment,
    crystal:{
      ...experiment.crystal,
      vapor:Array.from(experiment.crystal.vapor),
      deposit:Array.from(experiment.crystal.deposit),
      frozen:Array.from(experiment.crystal.frozen),
      birth:Array.from(experiment.crystal.birth)
    }
  })
  const data={current:serialize(current),records:records.map(record=>({...record,experiment:serialize(record.experiment)}))}
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
  const link=document.createElement('a');link.href=url;link.download='六出-实验记录.json';link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
