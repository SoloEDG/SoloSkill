import type {Reading,Setting} from '../../../shared/document';
export function saveEvidence(readings:Reading[],settings:Record<string,Setting>) {
  const blob=new Blob([JSON.stringify({version:1,readings,settings},null,2)],{type:'application/json'});
  const url=URL.createObjectURL(blob);
  const a=document.createElement('a');a.href=url;a.download='余墨-古卷证据.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
