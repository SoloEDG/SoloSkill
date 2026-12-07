export interface Flower {
  id: string
  name: string
  bearing: number
  distance: number
  nectar: number
  capacity: number
  color: string
  verified: boolean
}
export interface Dance {
  id: number
  source: string
  at: number
  sun: number
  angle: number
  duration: number
  yield: number
}
export interface Weather {direction: number; strength: number}
export interface Flight {
  bearing: number
  distance: number
  elapsed: number
  duration: number
  outward: number
  cost: number
  weather: Weather
  flowerId: string | null
  collected: number
  phase: 'out' | 'harvest' | 'home'
}
export interface Log {
  at: number
  text: string
}
export interface Colony {
  time: number
  honey: number
  flowers: Flower[]
  dances: Dance[]
  flight: Flight | null
  logs: Log[]
  nextDance: number
}
