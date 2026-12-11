import test from 'node:test'
import assert from 'node:assert/strict'
import { autoTime, autoSeason, weatherOf, today, linePool } from './logic.js'
import { LINES } from './config.js'

test('시간, 계절', () => {
  assert.deepEqual([5, 12, 18, 23].map(autoTime), ['dawn', 'day', 'dusk', 'night'])
  assert.deepEqual([4, 7, 10, 12].map(autoSeason), ['spring', 'summer', 'autumn', 'winter'])
})

test('날씨 코드, 서울 날짜', () => {
  assert.deepEqual([0, 3, 45, 61, 81, 95, 71, 86].map(weatherOf), ['', '', '', 'rain', 'rain', 'rain', 'snow', 'snow'])
  assert.equal(today(new Date('2026-12-09T16:00:00Z')), '2026-12-10') // 서울은 이미 다음 날 새벽 1시
})

test('할 말: 밤엔 밤 인사만, 낮엔 그 아이 말·계절·시간·날씨', () => {
  const night = linePool(LINES, 'ppomi', { season: 'winter', weather: 'snow', hour: 23 })
  assert.ok(night.every((l) => [...LINES.night.ppomi, ...LINES.night.both].includes(l)))
  const day = linePool(LINES, 'chamchi', { season: 'winter', weather: 'snow', hour: 9 })
  assert.ok(day.includes(LINES.snow.chamchi[0]) && day.includes(LINES.morning[0]) && !day.includes(LINES.snow.ppomi[0]))
  assert.ok(!linePool(LINES, 'ppomi', { season: 'summer', hour: 14 }).includes(LINES.winter[0]))
  for (const id of ['chamchi', 'ppomi']) for (const k of ['rain', 'snow', 'night']) assert.ok(LINES[k][id]?.length, `${k}.${id} 대사 없음`)
})
