import { FILM_DURATION, toolLabels, type Cue, type Sound } from '../../../shared/timeline'

export function syncReport(cues: readonly Cue[], sounds: readonly Sound[]) {
  const used = new Set<number>()
  const entries = cues.map((cue) => {
    const closest = sounds
      .filter((sound) => sound.tool === cue.tool && sound.from === undefined && !used.has(sound.id))
      .map((sound) => ({ sound, offset: sound.time - cue.time }))
      .sort((left, right) => Math.abs(left.offset) - Math.abs(right.offset))[0]
    if (!closest || Math.abs(closest.offset) > 0.42) return { cue, offset: null }
    used.add(closest.sound.id)
    return { cue, offset: closest.offset }
  })
  const timed = entries.flatMap((entry) => entry.offset === null ? [] : [Math.abs(entry.offset)])
  return {
    entries,
    scored: timed.length,
    mean: timed.length > 0 ? Math.round(timed.reduce((sum, offset) => sum + offset, 0) * 1000 / timed.length) : null,
  }
}

export function describeSound(sound: Sound) {
  const surface = { wood: '木板', metal: '金属', stone: '石板' }[sound.surface]
  return toolLabels[sound.tool] + ' · ' + (sound.tool === 'step' ? surface + ' · ' : '') +
    sound.time.toFixed(2) + ' 秒 · 力度 ' + Math.round(sound.power * 100) + '%'
}

export function playheadRatio(time: number) {
  return Math.min(1, Math.max(0, time / FILM_DURATION))
}
