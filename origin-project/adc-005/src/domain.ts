export type BenchConfig = { layout: 'array-of-structs' | 'structure-of-arrays' | 'blocked'; binding: 'local' | 'interleaved' | 'unbound'; allocator: 'per-item' | 'arena' | 'batch'; blockSize: number }
export type BenchSample = { run: number; throughput: number; p95: number; remote: number; checksum: string }

const layoutFactor: Record<BenchConfig['layout'], number> = { 'array-of-structs': 1.22, 'structure-of-arrays': .91, blocked: .82 }
const bindingFactor: Record<BenchConfig['binding'], number> = { local: .81, interleaved: 1.04, unbound: 1.18 }
const allocatorFactor: Record<BenchConfig['allocator'], number> = { 'per-item': 1.34, arena: .94, batch: .86 }

function workloadChecksum(seed: number): string {
  let state = seed >>> 0
  let hash = 2166136261
  for (let index = 0; index < 4096; index += 1) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    const input = state / 0xffffffff
    const output = Math.round((input * 1.75 + (index % 13) * 0.002) * 1e6)
    hash = Math.imul(hash ^ output, 16777619) >>> 0
  }
  return hash.toString(16).padStart(8, '0')
}

export function runModel(config: BenchConfig, count: number, seed: number): BenchSample[] {
  let state = seed >>> 0
  const random = () => { state = (Math.imul(state, 1664525) + 1013904223) >>> 0; return state / 0xffffffff }
  const blockPenalty = Math.abs(256 - config.blockSize) / 1600
  const baseNs = 65 * layoutFactor[config.layout] * bindingFactor[config.binding] * allocatorFactor[config.allocator] * (1 + blockPenalty)
  return Array.from({ length: count }, (_, index) => {
    const noise = (random() - .5) * .12
    const ns = baseNs * (1 + noise)
    const throughput = 1e9 / ns
    const p95 = ns * (1.12 + random() * .22)
    const remote = Math.max(3, Math.min(94, Math.round((config.binding === 'local' ? 12 : config.binding === 'interleaved' ? 47 : 68) + (config.layout === 'blocked' ? -8 : 0) + (random() - .5) * 12)))
    return { run: index + 1, throughput, p95, remote, checksum: workloadChecksum(seed) }
  })
}

export function summarize(samples: BenchSample[]) {
  const sorted = samples.map((sample) => sample.throughput).sort((a, b) => a - b)
  const mean = sorted.reduce((sum, value) => sum + value, 0) / Math.max(1, sorted.length)
  const variance = sorted.reduce((sum, value) => sum + (value - mean) ** 2, 0) / Math.max(1, sorted.length)
  return { mean, stddev: Math.sqrt(variance), min: sorted[0] ?? 0, max: sorted.at(-1) ?? 0, p95Latency: [...samples].sort((a, b) => a.p95 - b.p95)[Math.floor(samples.length * .95)]?.p95 ?? 0 }
}
