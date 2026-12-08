export type Precision = 'fp32' | 'fp64'
export type Reduction = 'left' | 'pairwise' | 'reverse'
export type DriftPoint = { step: number; reference: number; candidate: number; delta: number; tensor: string }
export type DriftRun = { points: DriftPoint[]; firstDivergence: DriftPoint | null; maxAbs: number; final: number; referenceFinal: number; checksum: string }

export function makeBatch(seed: number, count: number): number[] {
  let state = seed >>> 0
  return Array.from({ length: count }, (_, index) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    const jitter = (state / 0xffffffff - 0.5) * 0.0003
    return Math.sin(index * 0.173 + seed) * 0.012 + jitter + 0.001
  })
}

function cast(value: number, precision: Precision): number {
  return precision === 'fp32' ? Math.fround(value) : value
}

function reduce(values: number[], strategy: Reduction, precision: Precision): number {
  if (strategy === 'left') return values.reduce((sum, value) => cast(sum + value, precision), 0)
  const ordered = strategy === 'reverse' ? [...values].reverse() : [...values]
  let layer = ordered.map((value) => cast(value, precision))
  while (layer.length > 1) {
    const next: number[] = []
    for (let index = 0; index < layer.length; index += 2) next.push(index + 1 < layer.length ? cast(layer[index] + layer[index + 1], precision) : layer[index])
    layer = next
  }
  return layer[0] ?? 0
}

export function compareReduction(seed: number, batchSize: number, precision: Precision, strategy: Reduction, steps: number): DriftRun {
  const points: DriftPoint[] = []
  let maxAbs = 0
  let firstDivergence: DriftPoint | null = null
  let referenceFinal = 0
  let final = 0
  for (let step = 1; step <= steps; step += 1) {
    const batch = makeBatch(seed + step, batchSize)
    const reference = reduce(batch, 'pairwise', 'fp64')
    const candidate = reduce(batch, strategy, precision)
    const delta = candidate - reference
    referenceFinal += reference
    final += candidate
    maxAbs = Math.max(maxAbs, Math.abs(delta))
    const point = { step, reference, candidate, delta, tensor: `grad.block.${(step * 7) % 19}` }
    if (!firstDivergence && delta !== 0) firstDivergence = point
    if (step <= 100) points.push(point)
  }
  return { points, firstDivergence, maxAbs, final, referenceFinal, checksum: `${Math.abs(final * 1e6).toString(16).slice(0, 8)}-${steps.toString(16)}` }
}
