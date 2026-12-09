import { test } from 'node:test'
import assert from 'node:assert/strict'
import { baselineTokens, routeTokens, sampleConservation } from './domain'

test('overflow reporting preserves every input token identity', () => {
  const result = routeTokens(baselineTokens, 1)
  assert.equal(result.routes.length, baselineTokens.length)
  assert.ok(result.dropped.length > 0)
  assert.equal(result.processed + result.dropped.length, baselineTokens.length)
  assert.ok(sampleConservation(baselineTokens, result))
})

test('top score wins independent of candidate array order, ties use expert id', () => {
  const token = { ...baselineTokens[0], candidates: [{ expert: 1, score: 0.1 }, { expert: 0, score: 0.9 }] }
  assert.equal(routeTokens([token]).routes[0].expert, 0)
  token.candidates = [{ expert: 1, score: 0.5 }, { expert: 0, score: 0.5 }]
  assert.equal(routeTokens([token]).routes[0].expert, 0)
})

test('dispatch counts only admitted remote payloads', () => {
  const local = baselineTokens.map(t => ({ ...t, sourceDevice: 0, payloadBytes: 128 }))
  assert.deepEqual(routeTokens(local, 20, [0, 0, 0, 0]).deviceBytes, [0])
  const remote = local.map(t => ({ ...t, sourceDevice: 1 }))
  assert.deepEqual(routeTokens(remote, 1, [0, 0, 0, 0]).deviceBytes, [4 * 128, 0])
})

test('rejects duplicate token ids and nonfinite routing inputs', () => {
  assert.throws(() => routeTokens([baselineTokens[0], baselineTokens[0]]))
  assert.throws(() => routeTokens(baselineTokens, NaN))
  assert.throws(() => routeTokens([{ ...baselineTokens[0], candidates: [] }]))
})
