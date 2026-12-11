<script setup>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { createPlanet } from './planet.js'
import { store } from './store.js'
import { today, autoSeason, autoTime, weatherOf, linePool } from './logic.js'
import { LINES } from './config.js'
import { musicBox } from './musicbox.js'

const SEASON_KO = { spring: '봄', summer: '여름', autumn: '가을', winter: '겨울' }
const TIME_KO = { dawn: '새벽', day: '낮', dusk: '노을', night: '밤' }
const day = today()

const canvas = ref(), overlay = ref()
const season = ref(autoSeason())
const time = ref(autoTime())
const weather = ref('') // 서울의 지금 날씨: rain | snow | ''
// 서울 시계와 날씨를 따라간다. 시간은 5분마다, 날씨는 30분마다 다시 본다
async function readWeather() {
  try {
    const r = await fetch('https://api.open-meteo.com/v1/forecast?latitude=37.57&longitude=126.98&current=weather_code')
    weather.value = weatherOf((await r.json()).current.weather_code)
  } catch {} // 날씨를 못 받으면 아무것도 안 내리는 채로 둔다
}
const clockTimer = setInterval(() => { season.value = autoSeason(); time.value = autoTime() }, 3e5)
const weatherTimer = setInterval(readWeather, 18e5)
const toast = ref('')
const zoomed = ref(false) // 강아지를 확대해 보는 중이면 제목을 비켜 준다
const ghost = reactive({ show: false, x: 0, y: 0, icon: '' })
const box = musicBox()
const playing = ref(false)
let planet, toastTimer, firstToday = !store.visits.includes(day), samples = []

if (firstToday) store.visits.push(day)

const status = computed(() => `지금 강아지별은 ${{ rain: '비 오는 ', snow: '눈 오는 ' }[weather.value] || ''}${SEASON_KO[season.value]} ${TIME_KO[time.value]}`)

function notify(text) {
  toast.value = text
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = ''), 3000)
}
const pick = (a) => a[Math.floor(Math.random() * a.length)]
function pickLine(id) {
  if (firstToday) return (firstToday = false), pick(LINES.hello)
  return pick(linePool(LINES, id, { season: season.value, weather: weather.value }))
}
function onPaw() {
  store.star = true
  notify('참치·뽀미 별자리를 찾았어!')
}

watch([season, time, weather], () => planet?.setLook({ season: season.value, time: time.value, weather: weather.value }))

// 간식·공 버튼: 꾹 눌러 끌기
function grab(e, icon) {
  e.currentTarget.setPointerCapture(e.pointerId)
  Object.assign(ghost, { show: true, x: e.clientX, y: e.clientY, icon })
  samples = [[e.clientX, e.clientY, e.timeStamp]]
}
function drag(e) {
  if (!ghost.show) return
  ghost.x = e.clientX
  ghost.y = e.clientY
  samples.push([e.clientX, e.clientY, e.timeStamp])
  if (samples.length > 5) samples.shift() // 마지막 순간의 속도만 본다
}
function release(e, kind) {
  if (!ghost.show) return
  ghost.show = false
  if (kind === 'snack') {
    if (!planet.dropSnack(e.clientX, e.clientY)) notify('간식을 꾹 눌러서 별 위에 놓아줘!')
    return
  }
  const [x0, y0, t0] = samples[0]
  const dt = Math.max(16, e.timeStamp - t0)
  const vx = (e.clientX - x0) / dt, vy = (e.clientY - y0) / dt
  if (vy > -0.15) notify('공을 꾹 누른 채 위로 휙 밀어줘!')
  else planet.throwBall(vx, vy)
}
// 키보드(Enter)로 눌렀을 때는 앞쪽에 놓고, 적당히 던진다
const keySnack = (e) => e.detail === 0 && planet.dropSnack()
const bubbles = () => planet.blowBubbles()
const keyBall = (e) => e.detail === 0 && planet.throwBall(0, -1.2)

onMounted(() => {
  planet = createPlanet(canvas.value, overlay.value, {
    onToast: notify, pickLine, onPaw,
    onZoom: (z) => (zoomed.value = z),
  })
  planet.setLook({ season: season.value, time: time.value, weather: weather.value })
  readWeather()
})
onBeforeUnmount(() => {
  clearInterval(clockTimer)
  clearInterval(weatherTimer)
  planet?.dispose()
})
</script>

<template>
  <div class="hero" :class="{ zoomed }" :data-time="time">
    <canvas ref="canvas" aria-label="참치와 뽀미가 사는 강아지별. 밀면 별이 돌아가요"></canvas>

    <header class="title">
      <p class="pen">저 하늘 어딘가</p>
      <h1>참치 &amp; 뽀미의 강아지별</h1>
      <p class="status">{{ status }}<span v-if="store.visits.length > 1" class="visits">, {{ store.visits.length }}번째 방문</span></p>
    </header>

    <!-- 말풍선은 제목보다 위에 그린다 -->
    <div ref="overlay" class="overlay"></div>

    <p class="toast pen" role="status">{{ toast }}</p>
    <div class="hud">
      <button class="hold" @pointerdown="grab($event, '🦴')" @pointermove="drag" @pointerup="release($event, 'snack')" @pointercancel="ghost.show = false" @click="keySnack">
        <span class="ico" aria-hidden="true">🦴</span>끌어서 간식
      </button>
      <button class="hold" @pointerdown="grab($event, '🎾')" @pointermove="drag" @pointerup="release($event, 'ball')" @pointercancel="ghost.show = false" @click="keyBall">
        <span class="ico" aria-hidden="true">🎾</span>휙 던지기
      </button>
      <button @click="bubbles"><span class="ico" aria-hidden="true">🫧</span>비눗방울</button>
      <button :aria-pressed="playing" @click="playing = box.toggle()"><span class="ico" aria-hidden="true">🎵</span>오르골</button>
    </div>
    <span v-if="ghost.show" class="ghost" :style="{ left: ghost.x + 'px', top: ghost.y + 'px' }">{{ ghost.icon }}</span>
  </div>
</template>
