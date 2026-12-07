export interface Ring {
  width: number
  observed: number
  damage: boolean
}

export interface Timber {
  id: string
  name: string
  source: string
  color: string
  rings: Ring[]
  start: number
  missingAfter: number[]
  fixed: boolean
}

export interface Pair {
  a: string
  b: string
  count: number
  score: number | null
  conflicts: number[]
}

export interface Archive {
  id: number
  time: string
  signature: string
  samples: Timber[]
  pairs: Pair[]
  verdict: string
}
