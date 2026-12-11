<script setup>
import { ref, shallowRef, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { createPlanet } from './planet.js'
import { store } from './store.js'
import { today, autoSeason, autoTime, weatherOf, linePool } from './logic.js'
import { LINES } from './config.js'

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
const planet = shallowRef() // 버튼이 바로 부른다
const zoomed = ref(false) // 강아지를 확대해 보는 중이면 제목을 비켜 준다
let toastTimer, firstToday = !store.visits.includes(day)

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
watch([season, time, weather], () => planet.value?.setLook({ season: season.value, time: time.value, weather: weather.value }))

onMounted(() => {
  planet.value = createPlanet(canvas.value, overlay.value, {
    onToast: notify, pickLine,
    onZoom: (z) => (zoomed.value = z),
  })
  planet.value.setLook({ season: season.value, time: time.value, weather: weather.value })
  readWeather()
})
onBeforeUnmount(() => {
  clearInterval(clockTimer)
  clearInterval(weatherTimer)
  planet.value?.dispose()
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
      <!-- 놀이는 전부 한 번 누르면 된다 -->
      <button @click="planet.dropSnack()"><span class="ico" aria-hidden="true">🦴</span>간식 주기</button>
      <button @click="planet.throwBall()"><span class="ico" aria-hidden="true">🎾</span>공 던지기</button>
      <button @click="planet.blowBubbles()"><span class="ico" aria-hidden="true">🫧</span>비눗방울</button>
      <button @click="planet.chaseButterfly()"><span class="ico" aria-hidden="true">🦋</span>나비 쫓기</button>
      <button @click="planet.squeakToy()"><span class="ico" aria-hidden="true">🐤</span>삑삑이</button>
    </div>
  </div>
</template>
