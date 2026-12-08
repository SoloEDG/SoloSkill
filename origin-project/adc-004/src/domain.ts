export type EventRecord = { id: string; minute: number; bucket: string; amount: number; windowMinute?: number; arrivalMinute?: number }
export type Policies = { duplicates: 'ignore' | 'apply'; late: 'include' | 'drop'; ordering: 'event-time' | 'arrival-time' }
export type StreamSnapshot = { offset: number; total: number; buckets: Record<string, number> }
export type StreamState = { total: number; count: number; buckets: Record<string, number>; accepted: EventRecord[]; dropped: EventRecord[]; duplicateIds: Set<string>; watermark: number; snapshots: StreamSnapshot[] }

export const streamFixture: EventRecord[] = [
  { id: 'evt-101', minute: 10, bucket: 'north', amount: 14 }, { id: 'evt-102', minute: 11, bucket: 'south', amount: 9 },
  { id: 'evt-103', minute: 12, bucket: 'north', amount: 18 }, { id: 'evt-104', minute: 13, bucket: 'west', amount: 7 },
  { id: 'evt-105', minute: 14, bucket: 'south', amount: 11 }, { id: 'evt-106', minute: 15, bucket: 'west', amount: 13 },
  { id: 'evt-107', minute: 16, bucket: 'north', amount: 8 }, { id: 'evt-108', minute: 18, bucket: 'south', amount: 17 },
  { id: 'evt-109', minute: 17, bucket: 'west', amount: 6 }, { id: 'evt-110', minute: 19, bucket: 'north', amount: 12 },
]

export function emptyState(): StreamState {
  return { total: 0, count: 0, buckets: { north: 0, south: 0, west: 0 }, accepted: [], dropped: [], duplicateIds: new Set(), watermark: 0, snapshots: [{ offset: 0, total: 0, buckets: { north: 0, south: 0, west: 0 } }] }
}

export function ingest(state: StreamState, event: EventRecord, policies: Policies, arrivalMinute = event.minute): StreamState {
  const windowMinute = policies.ordering === 'event-time' ? event.minute : arrivalMinute
  const acceptedEvent = { ...event, windowMinute, arrivalMinute }
  const duplicate = state.duplicateIds.has(event.id)
  const late = windowMinute < state.watermark - 2
  const duplicateIds = new Set(state.duplicateIds).add(event.id)
  if ((duplicate && policies.duplicates === 'ignore') || (late && policies.late === 'drop')) {
    return { ...state, duplicateIds, dropped: [...state.dropped, event] }
  }
  const accepted = [...state.accepted, acceptedEvent]
  const contribution = [...accepted].sort((a, b) => (a.windowMinute ?? a.minute) - (b.windowMinute ?? b.minute) || a.id.localeCompare(b.id))
  const buckets = { north: 0, south: 0, west: 0 }
  let total = 0
  for (const item of contribution) {
    total += item.amount
    buckets[item.bucket as keyof typeof buckets] += item.amount
  }
  const count = contribution.length
  const snapshots = count > 0 && count % 4 === 0 ? [...state.snapshots, { offset: count, total, buckets }] : state.snapshots
  return { total, count, buckets, accepted, dropped: state.dropped, duplicateIds, watermark: Math.max(state.watermark, windowMinute), snapshots }
}
