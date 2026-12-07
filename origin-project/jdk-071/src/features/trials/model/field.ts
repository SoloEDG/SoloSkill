import type { Frame, Pendulum, Platform, Sample, Trial } from '../../../shared/document'

export function capture(frame: Frame, pendulums: Pendulum[], platform: Platform, samples: Sample[], index: number): Trial {
  return {
    time: frame.time,
    platform: { ...platform },
    pendulums: pendulums.map(pendulum => ({ ...pendulum })),
    samples: samples.slice(),
    label: '实验 ' + String(index).padStart(2, '0'),
  }
}
