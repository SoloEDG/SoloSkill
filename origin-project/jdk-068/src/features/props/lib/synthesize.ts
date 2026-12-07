import type { Sound, Surface } from '../../../shared/timeline'
import { soundLengths } from '../model/catalog'

export const mixRate = 24_000
const tau = Math.PI * 2
const shoe: Record<Surface, { bass: number; high: number; decay: number; grit: number }> = {
  stone: { bass: 126, high: 650, decay: 32, grit: 0.46 },
  wood: { bass: 207, high: 470, decay: 19, grit: 0.23 },
  metal: { bass: 350, high: 1067, decay: 12, grit: 0.33 },
}

export function synthesize(sound: Sound) {
  const duration = soundLengths[sound.tool]
  const result = new Float32Array(Math.round(duration * mixRate))
  const material = shoe[sound.surface]
  let seed = (sound.id * 91771 + 91) | 0
  let smoothed = 0
  for (let sample = 0; sample < result.length; sample++) {
    seed = (Math.imul(seed, 1664525) + 1013904223) | 0
    const noise = seed / 2147483648
    const time = sample / mixRate
    smoothed += (noise - smoothed) * 0.13

    let value: number
    if (sound.tool === 'step') {
      const bass = 0.48 * Math.sin(tau * material.bass * time) * Math.exp(-time * material.decay)
      const ring = 0.19 * Math.sin(tau * material.high * time) * Math.exp(-time * material.decay * 1.27)
      const hit = (noise * 0.55 + smoothed) * material.grit * Math.exp(-time * 52)
      value = bass + ring + hit
    } else if (sound.tool === 'cloth') {
      const flutter = 0.4 + 0.6 * Math.abs(Math.sin(tau * (24 + sound.power * 29) * time))
      value = (noise * 0.22 + smoothed * 1.3) * flutter * Math.sin(Math.PI * time / duration) * 0.7
    } else {
      const hit = (0.79 * Math.sin(tau * 115 * time) + smoothed * 0.83) * Math.exp(-time * 17)
      const rebound = Math.max(0, time - 0.095)
      value = hit + 0.22 * Math.sin(tau * 174 * rebound) * Math.exp(-rebound * 19)
    }
    const edges = Math.min(1, time * 350, (duration - time) * 145)
    result[sample] = value * Math.max(0, edges) * sound.power
  }
  return result
}
