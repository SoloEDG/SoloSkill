import type {Archive} from '../../../shared/document'
export function downloadArchive(archive:Archive) {
  const blob=new Blob([JSON.stringify(archive,null,2)],{type:'application/json'})
  const url=URL.createObjectURL(blob)
  const link=document.createElement('a')
  link.href=url
  link.download='木年拼图-证据-'+archive.id+'.json'
  link.click()
  window.setTimeout(()=>URL.revokeObjectURL(url),1000)
}
