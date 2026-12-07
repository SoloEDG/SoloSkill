import { useEffect, useRef, type ReactNode } from 'react'
import { Aperture } from 'lucide-react'
import { frameTime } from '../../../shared/timeline'
import { drawFrame } from '../lib/drawFrame'
import { clip, surfaceAt } from '../model/clip'

export function FilmMonitor({ time, transport }: { time: number; transport: ReactNode }) {
  const screen = useRef<HTMLCanvasElement>(null)
  const material = surfaceAt(time)

  useEffect(() => {
    const context = screen.current?.getContext('2d')
    if (context) drawFrame(context, time)
  }, [time])

  return (
    <section className="monitor" aria-labelledby="monitor-heading">
      <div className="section-heading monitor-heading">
        <div>
          <span className="section-kicker"><Aperture size={13} /> 画面监看</span>
          <h2 id="monitor-heading">《{clip.title}》</h2>
        </div>
        <span className="tiny-type">12 秒 / 24 FPS</span>
      </div>
      <div className="film-window">
        <canvas ref={screen} width={clip.width} height={clip.height} aria-label="闭馆之后短片画面" />
        <span className="frame-time">{frameTime(time)}</span>
        <span className="surface-tag" data-surface={material.name}><i />{material.label}</span>
      </div>
      {transport}
    </section>
  )
}
