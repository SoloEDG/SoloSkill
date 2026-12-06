import {useMemo,useState} from 'react';
import type {Mark,Setting} from '../shared/document';
import {folios,folioById} from '../features/browse';
import {evaluateMark,makeMark} from '../features/annotation';
const initial=():Record<string,Setting>=>Object.fromEntries(folios.map(f=>[f.id,{band:'visible',offset:{x:0,y:0},region:null,mix:.85}]));
export function useArchive() {
  const [selected,setSelected]=useState(folios[0].id);
  const [settings,setSettings]=useState(initial);
  const [marks,setMarks]=useState<Mark[]>([]);
  const folio=folioById(selected),setting=settings[selected];
  const readings=useMemo(()=>marks.map(m=>evaluateMark(m,folioById(m.folio),settings[m.folio].offset,settings[m.folio].band)),[marks,settings]);
  function update(patch:Partial<Setting>) {setSettings(old=>({...old,[selected]:{...old[selected],...patch}}));}
  function add(symbol:string){const mark=makeMark(folio,setting,symbol);if(mark)setMarks(old=>[...old.filter(m=>m.folio!==selected),mark]);}
  return {folios,folio,selected,setSelected,settings,setting,update,readings,add,remove:(id:string)=>setMarks(old=>old.filter(m=>m.id!==id))};
}
