export function round(value: number, places = 2) {
  const factor = 10 ** places
  return Math.round(value * factor) / factor
}

export function clamp(value: number, low: number, high: number) {
  return Math.min(high, Math.max(low, value))
}
