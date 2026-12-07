import type {Entry,World} from '../../../shared/world'
export function downloadRoute(initial:World,history:Entry[]) {
  const content=JSON.stringify({initial,steps:history},null,2)
  const url=URL.createObjectURL(new Blob([content],{type:'application/json'}))
  const link=document.createElement('a')
  link.href=url
  link.download='维隙-路线.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
