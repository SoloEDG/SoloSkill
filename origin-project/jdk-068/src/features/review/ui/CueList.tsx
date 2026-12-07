import { ChevronRight, ListTodo } from 'lucide-react'
import { frameTime, type Sound, type Cue } from '../../../shared/timeline'
import { syncReport } from '../lib/sync'

export function CueList({ cues, time, sounds, locked, onSeek }: {
  cues: readonly Cue[]
  time: number
  sounds: readonly Sound[]
  locked: boolean
  onSeek: (time: number) => void
}) {
  const report = syncReport(cues, sounds)
  const next = cues.findIndex((cue) => cue.time > time + 0.12)
  const current = next < 0 ? cues.length - 1 : next - 1
  const first = Math.max(0, Math.min(cues.length - 3, current - 1))
  return (
    <section className="cue-list" aria-label="动作提示">
      <h3><ListTodo size={14} /> 动作提示 <small>{report.scored} / {cues.length} 已匹配</small></h3>
      {report.entries.slice(first, first + 3).map(({ cue, offset }, index) => {
        const milliseconds = offset === null ? null : Math.round(offset * 1000)
        return (
          <button key={cue.time} data-current={first + index === current} disabled={locked} onClick={() => onSeek(cue.time)}>
            <span className="cue-time">{frameTime(cue.time)}</span>
            <span>{cue.label}</span>
            <small>{milliseconds === null ? '缺音' : (milliseconds >= 0 ? '+' : '−') + Math.abs(milliseconds) + ' ms'}</small>
            <ChevronRight size={13} />
          </button>
        )
      })}
    </section>
  )
}
