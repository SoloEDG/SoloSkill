import { FILM_DURATION, type Cue, type Surface } from '../../../shared/timeline'

export const clip = {
  title: '闭馆之后',
  duration: FILM_DURATION,
  width: 960,
  height: 540,
  surfaces: [
    { name: 'stone', at: 0, label: '石板' },
    { name: 'wood', at: 4, label: '木板' },
    { name: 'metal', at: 8, label: '金属' },
  ] as const satisfies ReadonlyArray<{ name: Surface; at: number; label: string }>,
  cues: [
    { time: 0.82, label: '石板落脚', tool: 'step' },
    { time: 1.59, label: '石板落脚', tool: 'step' },
    { time: 2.32, label: '石板落脚', tool: 'step' },
    { time: 3.31, label: '拉紧外套', tool: 'cloth' },
    { time: 4.46, label: '木板落脚', tool: 'step' },
    { time: 5.24, label: '木板落脚', tool: 'step' },
    { time: 6.03, label: '木板落脚', tool: 'step' },
    { time: 6.77, label: '木板落脚', tool: 'step' },
    { time: 7.38, label: '包裹掉落', tool: 'drop' },
    { time: 8.45, label: '金属落脚', tool: 'step' },
    { time: 9.29, label: '金属落脚', tool: 'step' },
    { time: 9.86, label: '掠过大衣', tool: 'cloth' },
    { time: 10.49, label: '金属落脚', tool: 'step' },
  ] satisfies Cue[],
}

export function surfaceAt(time: number) {
  return clip.surfaces[time >= 8 ? 2 : time >= 4 ? 1 : 0]
}
