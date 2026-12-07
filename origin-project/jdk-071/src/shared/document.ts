export interface Pendulum {
  id: number
  color: string
  bpm: number
  phase: number
}

export interface Rotor {
  id: number
  angle: number
  velocity: number
}

export interface Platform {
  mass: number
  friction: number
  spring: number
}

export interface Frame {
  time: number
  x: number
  vx: number
  rotors: Rotor[]
}

export interface Sample {
  time: number
  x: number
  phases: Record<number, number>
}

export interface Trial {
  time: number
  platform: Platform
  pendulums: Pendulum[]
  samples: Sample[]
  label: string
}
