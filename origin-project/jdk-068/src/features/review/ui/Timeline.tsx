import { useEffect, useRef, type PointerEvent } from 'react'
import { AudioLines, ScanLine } from 'lucide-react'
import { FILM_DURATION, FILM_FPS, toolLabels, type Sound, type Cue, type Span, type Tool } from '../../../shared/timeline'
import { toolOrder } from '../../props'
import { describeSound, playheadRatio, syncReport } from '../lib/sync'
import { paintWave } from '../lib/paintWave'

const colors = { step: '#85b5df', cloth: '#b4a1f2', drop: '#f19b76' }

function Wave({ tool, samples }: { tool: Tool; samples: Float32Array }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => { if (canvas.current) paintWave(canvas.current, samples, colors[tool]) }, [samples, tool])
  return <canvas ref={canvas} width="1020" height="39" aria-hidden="true" />
}

const position = (time: number) => (playheadRatio(time) * 100) + '%'

export function Timeline({ cues, time, sounds, tracks, span, locked, take, compare, hasA, onCompare, onSeek, onSpan }: {
  cues: Cue[]
  time: number
  sounds: readonly Sound[]
  tracks: Record<Tool, Float32Array>
  span: Span | null
  locked: boolean
  take: number
  compare: 'A' | 'B'
  hasA: boolean
  onCompare: (take: 'A' | 'B') => void
  onSeek: (value: number) => void
  onSpan: (span: Span | null) => void
}) {
  const gesture = useRef<{ start: number; x: number } | null>(null)
  const report = syncReport(cues, sounds)

  function eventTime(event: PointerEvent<HTMLDivElement>) {
    const rect = event.currentTarget.getBoundingClientRect()
    return Math.round(playheadRatio((event.clientX - rect.left) / rect.width * FILM_DURATION) * FILM_DURATION * FILM_FPS) / FILM_FPS
  }

  return (
    <section className="timeline" aria-labelledby="timeline-heading">
      <div className="section-heading">
        <div>
          <span className="section-kicker"><AudioLines size={14} /> 同步回看</span>
          <h2 id="timeline-heading">拟音时间轴</h2>
        </div>
        <div className="compare-wrap">
          <span className="offset">平均偏差 <strong>{report.mean === null ? '—' : report.mean + ' ms'}</strong></span>
          <div className="compare" aria-label="对比录次">
            <button disabled={!hasA || locked} aria-pressed={compare === 'A'} onClick={() => onCompare('A')}>A 修正前</button>
            <button disabled={locked} aria-pressed={compare === 'B'} onClick={() => onCompare('B')}>B 当前</button>
          </div>
        </div>
      </div>
      <div className="sequence">
        <div className="lane-labels">
          <span>录次 {String(take).padStart(2, '0')}</span>
          {toolOrder.map((tool) => <strong key={tool}><i style={{ background: colors[tool] }} />{toolLabels[tool]}</strong>)}
        </div>
        <div className="lanes" data-locked={locked} aria-label="时间轴轨道"
          onPointerDown={(event) => {
            if (locked || event.button !== 0) return
            gesture.current = { start: eventTime(event), x: event.clientX }
            event.currentTarget.setPointerCapture(event.pointerId)
          }}
          onPointerMove={(event) => {
            if (!gesture.current || Math.abs(event.clientX - gesture.current.x) < 6) return
            const here = eventTime(event)
            onSpan({ start: Math.min(gesture.current.start, here), end: Math.max(gesture.current.start, here) })
          }}
          onPointerUp={(event) => {
            if (gesture.current && Math.abs(event.clientX - gesture.current.x) < 6) onSeek(eventTime(event))
            gesture.current = null
          }}
          onLostPointerCapture={() => { gesture.current = null }}>
          <div className="ruler">{[0, 2, 4, 6, 8, 10, 12].map((second) => <span key={second}>{String(second).padStart(2, '0')}s</span>)}</div>
          {toolOrder.map((tool) => (
            <div className="wave-lane" key={tool}>
              <Wave tool={tool} samples={tracks[tool]} />
              {cues.filter((cue) => cue.tool === tool).map((cue) => (
                <span className="cue-mark" key={cue.time} style={{ left: position(cue.time) }} title={cue.label} />
              ))}
              {sounds.filter((sound) => sound.tool === tool).map((sound) => (
                <span className="sound-mark" key={sound.id + ':' + (sound.from ?? 'origin')} role="img"
                  aria-label={describeSound(sound)} title={describeSound(sound)} style={{ left: position(sound.from ?? sound.time), background: colors[tool] }} />
              ))}
            </div>
          ))}
          {span && <div className="selection" aria-label="补录选区" style={{ left: position(span.start), width: position(span.end - span.start) }} />}
          <div className="playhead" style={{ left: position(time) }} />
        </div>
      </div>
      <div className="timeline-foot"><ScanLine size={14} /><span>点击跳转 · 拖动圈选补录区间</span></div>
    </section>
  )
}
