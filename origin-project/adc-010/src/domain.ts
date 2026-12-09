export type Token = { id: string; sample: string; sourceDevice?: number; payloadBytes?: number; candidates: Array<{ expert: number; score: number }> }
export type Route = { token: string; sample: string; expert: number; device: number; score: number; overflow: boolean }
export type RouteResult = { routes: Route[]; expertLoads: number[]; deviceBytes: number[]; dropped: string[]; processed: number }
export const baselineTokens: Token[] = [
  { id: 't00', sample: 's0', candidates: [{ expert: 0, score: 0.92 }, { expert: 1, score: 0.08 }] },
  { id: 't01', sample: 's0', candidates: [{ expert: 0, score: 0.88 }, { expert: 2, score: 0.12 }] },
  { id: 't02', sample: 's1', candidates: [{ expert: 1, score: 0.81 }, { expert: 2, score: 0.19 }] },
  { id: 't03', sample: 's1', candidates: [{ expert: 2, score: 0.77 }, { expert: 3, score: 0.23 }] },
  { id: 't04', sample: 's2', candidates: [{ expert: 0, score: 0.74 }, { expert: 3, score: 0.26 }] },
  { id: 't05', sample: 's2', candidates: [{ expert: 3, score: 0.69 }, { expert: 1, score: 0.31 }] },
]

export function routeTokens(tokens = baselineTokens, capacity = 2, deviceMap = [0, 0, 1, 1]): RouteResult {
  if (!Number.isSafeInteger(capacity) || capacity < 0 || !deviceMap.length || deviceMap.some(d => !Number.isSafeInteger(d) || d < 0 || d > 1023)) throw new Error('invalid capacity or device mapping')
  if (new Set(tokens.map(t => t.id)).size !== tokens.length) throw new Error('duplicate token identity')
  for (const token of tokens) {
    if (!Number.isSafeInteger(token.sourceDevice ?? 0) || (token.sourceDevice ?? 0) < 0 || (token.sourceDevice ?? 0) > 1023 || !Number.isSafeInteger(token.payloadBytes ?? 4096) || (token.payloadBytes ?? 4096) < 0) throw new Error('invalid transport metadata')
    if (!token.candidates.length || token.candidates.some(c => !Number.isSafeInteger(c.expert) || c.expert < 0 || c.expert >= deviceMap.length || !Number.isFinite(c.score))) throw new Error('invalid expert candidate')
  }
  const expertLoads = Array.from({ length: deviceMap.length }, () => 0)
  const deviceBytes = Array.from({ length: Math.max(...deviceMap, ...tokens.map(t => t.sourceDevice ?? 0)) + 1 }, () => 0)
  const routes: Route[] = []
  const dropped: string[] = []
  for (const token of tokens) {
    const choice = token.candidates.reduce((best, candidate) => candidate.score > best.score || (candidate.score === best.score && candidate.expert < best.expert) ? candidate : best)
    const overflow = expertLoads[choice.expert] >= capacity
    if (overflow) dropped.push(token.id)
    else expertLoads[choice.expert] += 1
    // Logical dispatch payload only: no network latency, result return, or protocol overhead.
    if (!overflow && deviceMap[choice.expert] !== (token.sourceDevice ?? 0)) deviceBytes[deviceMap[choice.expert]] += token.payloadBytes ?? 4096
    routes.push({ token: token.id, sample: token.sample, expert: choice.expert, device: deviceMap[choice.expert], score: choice.score, overflow })
  }
  return { routes, expertLoads, deviceBytes, dropped, processed: routes.filter((route) => !route.overflow).length }
}

export function sampleConservation(tokens: Token[], result: RouteResult): boolean {
  const inputIds = tokens.map((token) => token.id).sort()
  const outputIds = result.routes.map((route) => route.token).sort()
  return inputIds.length === outputIds.length && inputIds.every((id, index) => id === outputIds[index])
}
