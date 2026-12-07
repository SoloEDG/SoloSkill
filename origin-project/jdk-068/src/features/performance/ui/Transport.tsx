import { Circle, Play, RotateCcw, Square } from 'lucide-react'
import { FILM_DURATION, frameTime } from '../../../shared/timeline'

type Props = {
  time: number
  mode: 'idle' | 'play' | 'record' | 'punch'
  locked: boolean
  onPlay: () => void
  onRecord: () => void
  onStop: () => void
  onSeek: (time: number) => void
}

export function Transport({ time, mode, locked, onPlay, onRecord, onStop, onSeek }: Props) {
  const idle = mode === 'idle'
  const recording = mode === 'record' || mode === 'punch'
  return (
    <div className="transport" aria-label="播放控制">
      <button className="icon-button" aria-label="回到起点" title="回到起点" disabled={locked || recording} onClick={() => onSeek(0)}>
        <RotateCcw size={17} />
      </button>
      <button className="play-control" aria-label={idle ? '播放' : '停止'} disabled={locked}
        onClick={idle ? onPlay : onStop}>{idle ? <Play size={19} fill="currentColor" /> : <Square size={17} fill="currentColor" />}</button>
      <button className="icon-button record-control" disabled={locked || !idle} aria-label="从头录制" title="从头录制" onClick={onRecord}>
        <Circle size={16} fill="currentColor" />
      </button>
      <input type="range" min="0" max={FILM_DURATION} step="0.01" value={time} disabled={locked || recording}
        aria-label="播放位置" onChange={(event) => onSeek(Number(event.target.value))} />
      <output aria-label="监看时码">{frameTime(time)} <em>/ 00:12:00</em></output>
    </div>
  )
}
