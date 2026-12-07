import { Box, Footprints, MoveHorizontal, Shirt } from 'lucide-react'
import { useRef, type PointerEvent } from 'react'
import type { Tool } from '../../../shared/timeline'
import { tools } from '../model/catalog'

const icons = { step: Footprints, cloth: Shirt, drop: Box }

export function PropRack({ active, power, disabled, onSound }: {
  active: Tool | null
  power: number
  disabled: boolean
  onSound: (tool: Tool, power: number) => void
}) {
  const drag = useRef<{ id: number; x: number; time: number } | null>(null)

  function move(event: PointerEvent<HTMLButtonElement>) {
    const previous = drag.current
    if (!previous || event.pointerId !== previous.id) return
    const distance = Math.abs(event.clientX - previous.x)
    if (distance < 3 || event.timeStamp - previous.time < 37) return
    const speed = distance / Math.max(16, event.timeStamp - previous.time)
    onSound('cloth', Math.min(1, 0.24 + speed * 0.77))
    drag.current = { id: event.pointerId, x: event.clientX, time: event.timeStamp }
  }

  return (
    <div className="rack">
      <h3>拟音道具</h3>
      {tools.map((tool) => {
        const Icon = icons[tool.id]
        const isCloth = tool.id === 'cloth'
        return (
          <button key={tool.id} className="prop" disabled={disabled}
            data-active={active === tool.id} aria-label={tool.label + ' ' + tool.key}
            onClick={(event) => { if (!isCloth || event.detail === 0) onSound(tool.id, 0.67) }}
            onPointerDown={(event) => {
              if (!isCloth || event.button !== 0) return
              event.currentTarget.setPointerCapture(event.pointerId)
              drag.current = { id: event.pointerId, x: event.clientX, time: event.timeStamp }
              onSound('cloth', 0.24)
            }}
            onPointerMove={isCloth ? move : undefined}
            onLostPointerCapture={() => { drag.current = null }}>
            <span className={'prop-icon ' + tool.id}><Icon size={23} /></span>
            <span className="prop-copy"><strong>{tool.choice}</strong><span>{tool.label} · {tool.hint}</span></span>
            {isCloth && <MoveHorizontal className="drag-icon" size={15} />}
            <kbd>{tool.key}</kbd>
          </button>
        )
      })}
      <div className="touch-meter" aria-label="演奏力度">
        <span>演奏力度</span>
        <div className="meter-track"><i style={{ width: Math.round(power * 100) + '%' }} /></div>
        <output>{Math.round(power * 100)}%</output>
      </div>
    </div>
  )
}
