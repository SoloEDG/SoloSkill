import type {Entry} from '../../../shared/world'

export function summarizeRoute(history: Entry[], pointer: number | null) {
  const visible = history.slice(0, pointer ?? history.length)
  const crossings = visible.filter(entry => entry.accepted && entry.axis === 'w')
  const obstacles = visible.filter(entry => !entry.accepted)
  return {
    crossings: crossings.length,
    obstacles: obstacles.length,
    slices: [...new Set([0, ...crossings.map(entry => entry.frame.player.w)])],
  }
}
