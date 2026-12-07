import { useRef, useState } from 'react'
import { selectFormat, saveMovie } from '../lib/format'
import { recordMovie } from '../lib/recordMovie'

export function useDelivery() {
  const [format] = useState(selectFormat)
  const [running, setRunning] = useState(false)
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState('')
  const busy = useRef(false)

  async function exportTake(samples: Float32Array, title: string, take: number) {
    if (!format || busy.current) return
    busy.current = true
    setRunning(true)
    setProgress(0)
    setMessage('')
    try {
      const blob = await recordMovie(samples, format.mimeType, setProgress)
      saveMovie(blob, title + ' - 录次 ' + take + '.' + format.extension)
      setMessage('已导出录次 ' + take + ' 的成片。')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : '无法编码成片，请重试。')
    } finally {
      busy.current = false
      setRunning(false)
    }
  }

  return { format, running, progress, message, exportTake }
}
