// 화면 없이 계산만 하는 부분 (logic.test.js 로 확인)

// 날짜·계절·시간은 어디서 보든 서울 기준
const seoul = (opt, d = new Date()) => +new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Seoul', ...opt }).format(d)
export const today = (d = new Date()) => d.toLocaleDateString('sv', { timeZone: 'Asia/Seoul' }) // YYYY-MM-DD

export const autoSeason = (m = seoul({ month: 'numeric' })) =>
  m >= 3 && m <= 5 ? 'spring' : m >= 6 && m <= 8 ? 'summer' : m >= 9 && m <= 11 ? 'autumn' : 'winter'

export const seoulHour = () => seoul({ hour: 'numeric', hourCycle: 'h23' })
export const autoTime = (h = seoulHour()) =>
  h >= 5 && h < 7 ? 'dawn' : h >= 7 && h < 17 ? 'day' : h >= 17 && h < 20 ? 'dusk' : 'night'

// Open-Meteo 날씨 코드 → 'rain' | 'snow' | '' (맑음·흐림·안개는 아무것도 안 내린다)
export const weatherOf = (code) =>
  (code >= 71 && code <= 77) || code === 85 || code === 86 ? 'snow' : (code >= 51 && code <= 67) || (code >= 80 && code <= 82) || code >= 95 ? 'rain' : ''

// 아이를 누르면 할 말 후보: 밤엔 밤 인사, 아니면 그 아이 말 + 계절 + 시간대 + 날씨(두 배로 자주)
export function linePool(L, id, { season, weather = '', hour = seoulHour() }) {
  const time = autoTime(hour)
  if (time === 'night') return [...L.night[id], ...L.night[id], ...L.night.both]
  const when = time === 'day' ? (hour < 11 ? L.morning : L.afternoon) : L[time]
  const sky = L[weather]?.[id] || []
  return [...L[id], ...L[season], ...when, ...sky, ...sky]
}
