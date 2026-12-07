import { Download } from 'lucide-react'

export function ExportAction({ name, running, locked, progress, onExport }: {
  name?: string
  running: boolean
  locked: boolean
  progress: number
  onExport: () => void
}) {
  return (
    <button className="export-action" disabled={!name || locked || running} onClick={onExport}
      title={name ? '导出当前回看版本的画面与拟音' : '当前浏览器不支持成片编码'}>
      <Download size={16} />
      {running ? '编码 ' + Math.floor(progress * 100) + '%' : '导出成片'}
      {name && !running && <small>{name}</small>}
    </button>
  )
}
