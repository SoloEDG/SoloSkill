import { CircleDot, Play } from 'lucide-react'
import { FILM_DURATION, FILM_FPS, frameTime, type Span } from '../../../shared/timeline'

const frame = 1 / FILM_FPS

export function PunchControls({ selection, locked, previewDisabled, onChange, onPlay, onPunch }: {
  selection: Span | null
  locked: boolean
  previewDisabled: boolean
  onChange: (selection: Span | null) => void
  onPlay: (span: Span) => void
  onPunch: (span: Span) => void
}) {
  const span = selection ?? { start: 0, end: FILM_DURATION }
  const valid = selection !== null && span.end - span.start > frame
  return (
    <section className="punch-controls" aria-labelledby="punch-heading">
      <div>
        <h3 id="punch-heading">区间补录</h3>
        <span className="range-value">{selection ? frameTime(span.start) + ' → ' + frameTime(span.end) : '尚未圈选'}</span>
      </div>
      <label>
        <span>入点</span>
        <input type="range" min="0" max={FILM_DURATION} step={frame} value={span.start} disabled={locked}
          onChange={(event) => onChange({ start: Math.min(Number(event.target.value), span.end - frame * 2), end: span.end })} />
      </label>
      <label>
        <span>出点</span>
        <input type="range" min="0" max={FILM_DURATION} step={frame} value={span.end} disabled={locked}
          onChange={(event) => onChange({ start: span.start, end: Math.max(Number(event.target.value), span.start + frame * 2) })} />
      </label>
      <div className="punch-actions">
        <button onClick={() => onChange(null)} disabled={locked || !selection}>清除</button>
        <button onClick={() => onPlay(span)} disabled={locked || previewDisabled || !valid}><Play size={15} />试听选区</button>
        <button className="punch-button" onClick={() => onPunch(span)} disabled={locked || !valid}><CircleDot size={16} />补录选区</button>
      </div>
    </section>
  )
}
