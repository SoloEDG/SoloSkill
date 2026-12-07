import { type Sound, type Span, type Take } from '../../../shared/timeline'
import { clip, surfaceAt } from '../../footage'
import { soundBounds } from '../../props'

const demoOffsets = [0.035, -0.052, 0.083, 0.13, 0.07, 0.1, -0.129, 0.057, 0.19, 0.07, -0.081, 0.12, 0.034]
const demo: Take = {
  number: 1,
  sounds: clip.cues.map((cue, index) => ({
    id: index + 1,
    tool: cue.tool,
    time: cue.time + demoOffsets[index],
    power: [0.68, 0.62, 0.9][index % 3],
    surface: surfaceAt(cue.time + demoOffsets[index]).name,
  })),
}

export type TakePair = { previous: Take | null; current: Take }

export const initialPair: TakePair = { previous: null, current: demo }

export function commitPunch(previous: readonly Sound[], recorded: readonly Sound[], span: Span): Sound[] {
  const surrounding = previous.flatMap((sound) => {
    const { start, end } = soundBounds(sound)
    if (end <= span.start || start >= span.end) return [sound]
    const kept: Sound[] = []
    if (start < span.start) kept.push({ ...sound, end: span.start })
    if (end > span.end) kept.push({ ...sound, from: span.end })
    return kept
  })
  return [...surrounding, ...recorded.map((sound) => ({ ...sound, end: span.end }))]
    .sort((left, right) => (left.from ?? left.time) - (right.from ?? right.time))
}
