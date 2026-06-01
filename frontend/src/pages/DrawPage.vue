<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'

import NumberGrid from '../components/NumberGrid.vue'
import QuestionCard from '../components/QuestionCard.vue'
import { useDrawStore } from '../stores/drawStore'
import type { DrawAnimationMode } from '../types/models'

const store = useDrawStore()

let revealTimer: number | null = null
let animationTimer: number | null = null

const animationActiveId = ref<string | null>(null)
const animationHint = ref('')
const marqueeCursor = ref(0)
const manualStopRequested = ref(false)
const manualStopArmed = ref(false)

let manualStopResolver: (() => void) | null = null

const stageQuestionIds = computed(() => {
  const selectedPool = new Set(store.config.selectedQuestionIds)
  const useAll = selectedPool.size === 0
  const drawnPool = new Set(store.drawState.drawnQuestionIds)

  const ids = store.questions
    .filter((item) => item.enabled && (useAll || selectedPool.has(item.id)) && !drawnPool.has(item.id))
    .map((item) => item.id)

  const targetId = store.animationTargetId
  if (targetId && !ids.includes(targetId)) {
    ids.push(targetId)
  }

  return ids
})

const isManualStopMode = computed(() => {
  return store.config.stopMode === 'manual'
})

const canStopDraw = computed(() => {
  return isManualStopMode.value && store.phase === 'DRAWING_ANIMATION' && manualStopArmed.value
})

const canStartDraw = computed(() => {
  return (
    !store.loading &&
    store.phase !== 'DRAWING_ANIMATION' &&
    store.phase !== 'REVEAL_WAIT' &&
    store.phase !== 'QUESTION_OPEN' &&
    store.questions.length > 0 &&
    store.availableCount > 0
  )
})

const canDrawAction = computed(() => {
  return canStartDraw.value || canStopDraw.value
})

const drawButtonLabel = computed(() => {
  if (store.loading) {
    return '抽取中...'
  }
  if (canStopDraw.value) {
    return '点击停止'
  }
  return store.config.drawButtonText
})

const hotkeyText = computed(() => {
  const drawPart = isManualStopMode.value ? '空格抽题/停止' : '空格抽题'
  return `快捷键：${drawPart} / Enter 完成答题 / R 重置本场`
})

const isDrawingAction = computed(() => {
  return store.loading || store.phase === 'DRAWING_ANIMATION' || store.phase === 'REVEAL_WAIT'
})

const currentThemeStyle = computed(() => {
  const theme = store.config.theme
  if (theme.backgroundType === 'image') {
    return {
      backgroundImage: `url(${theme.backgroundValue})`,
      backgroundSize: 'cover',
      backgroundPosition: 'center',
    }
  }

  return {
    background: theme.backgroundValue,
  }
})

const logoSrc = computed(() => store.config.theme.logoUrl?.trim() || '')

const logoEnabled = computed(() => {
  return store.config.theme.logoEnabled !== false
})

const logoSize = computed(() => {
  const value = Number(store.config.theme.logoSize)
  if (!Number.isFinite(value)) {
    return 56
  }
  return Math.max(24, Math.min(140, Math.round(value)))
})

const showLogo = computed(() => {
  return logoEnabled.value && logoSrc.value.length > 0
})

const activeDisplayId = computed(() => {
  return animationActiveId.value ?? store.animationTargetId
})

function clearRevealTimer() {
  if (revealTimer !== null) {
    window.clearTimeout(revealTimer)
    revealTimer = null
  }
}

function clearAnimationTimer() {
  if (animationTimer !== null) {
    window.clearInterval(animationTimer)
    window.clearTimeout(animationTimer)
    animationTimer = null
  }
}

function resolveManualStopWaiter() {
  if (manualStopResolver) {
    const resolver = manualStopResolver
    manualStopResolver = null
    resolver()
  }
}

function requestManualStop() {
  manualStopRequested.value = true
  resolveManualStopWaiter()
}

function resetManualStopState(forceStop = false) {
  if (forceStop) {
    manualStopRequested.value = true
  }
  manualStopArmed.value = false
  resolveManualStopWaiter()
}

function resetAnimationState() {
  resetManualStopState(true)
  clearAnimationTimer()
  animationActiveId.value = null
  animationHint.value = ''
}

function waitManualStopOrDelay(ms: number) {
  if (manualStopRequested.value) {
    return Promise.resolve()
  }

  return new Promise<void>((resolve) => {
    const timer = window.setTimeout(() => {
      if (manualStopResolver === resolver) {
        manualStopResolver = null
      }
      resolve()
    }, ms)

    const resolver = () => {
      window.clearTimeout(timer)
      if (manualStopResolver === resolver) {
        manualStopResolver = null
      }
      resolve()
    }

    manualStopResolver = resolver
  })
}

function wait(ms: number) {
  return new Promise<void>((resolve) => {
    window.setTimeout(() => resolve(), ms)
  })
}

async function resetSession(needConfirm = false) {
  if (needConfirm) {
    const confirmed = window.confirm('确认重置本场抽题记录？')
    if (!confirmed) {
      return
    }
  }

  clearRevealTimer()
  resetAnimationState()
  await store.startSession()
}

async function handleExternalReset() {
  await resetSession(false)
}

onMounted(async () => {
  await store.bootstrap()
  if (store.drawState.finished && store.availableCount === 0) {
    store.phase = 'ALL_DONE'
  } else if (store.phase === 'ALL_DONE') {
    store.clearAllDoneToGrid()
  }

  window.addEventListener('keydown', handleKeydown)
  window.addEventListener('draw:reset-session', handleExternalReset)
})

onUnmounted(() => {
  clearRevealTimer()
  resetAnimationState()
  window.removeEventListener('keydown', handleKeydown)
  window.removeEventListener('draw:reset-session', handleExternalReset)
})

async function playDirectAnimation(targetId: string) {
  animationHint.value = '直接揭晓'
  animationActiveId.value = targetId
  await wait(220)
}

function pickRandomId(ids: string[]) {
  const randomIndex = Math.floor(Math.random() * ids.length)
  return ids[randomIndex]
}

async function playRandomAnimation(targetId: string) {
  const ids = stageQuestionIds.value
  if (!ids.length) {
    animationActiveId.value = targetId
    return
  }

  animationHint.value = '随机滚动中...'

  await new Promise<void>((resolve) => {
    let tick = 0
    const maxTick = 16
    animationTimer = window.setInterval(() => {
      tick += 1
      animationActiveId.value = pickRandomId(ids)

      if (tick >= maxTick) {
        clearAnimationTimer()
        animationActiveId.value = targetId
        resolve()
      }
    }, 70)
  })

  await wait(240)
}

async function playMarqueeAnimation(targetId: string) {
  const ids = stageQuestionIds.value
  if (!ids.length) {
    animationActiveId.value = targetId
    return
  }

  const targetIndex = ids.findIndex((id) => id === targetId)
  if (targetIndex < 0) {
    animationActiveId.value = targetId
    return
  }

  animationHint.value = '跑马灯定位中...'

  let cursor = marqueeCursor.value % ids.length
  let totalSteps = targetIndex - cursor
  if (totalSteps < 0) {
    totalSteps += ids.length
  }
  totalSteps += ids.length

  await new Promise<void>((resolve) => {
    let steps = 0
    animationTimer = window.setInterval(() => {
      cursor = (cursor + 1) % ids.length
      animationActiveId.value = ids[cursor]
      steps += 1

      if (steps >= totalSteps) {
        clearAnimationTimer()
        marqueeCursor.value = cursor
        animationActiveId.value = targetId
        resolve()
      }
    }, 82)
  })

  await wait(240)
}

async function playMarqueeEaseAnimation(targetId: string) {
  const ids = stageQuestionIds.value
  if (!ids.length) {
    animationActiveId.value = targetId
    return
  }

  const targetIndex = ids.findIndex((id) => id === targetId)
  if (targetIndex < 0) {
    animationActiveId.value = targetId
    return
  }

  animationHint.value = '变速跑马灯中...'

  let cursor = marqueeCursor.value % ids.length
  let totalSteps = targetIndex - cursor
  if (totalSteps < 0) {
    totalSteps += ids.length
  }
  totalSteps += ids.length + Math.max(4, Math.floor(ids.length * 0.35))

  await new Promise<void>((resolve) => {
    let steps = 0

    const runStep = () => {
      cursor = (cursor + 1) % ids.length
      animationActiveId.value = ids[cursor]
      steps += 1

      if (steps >= totalSteps) {
        clearAnimationTimer()
        marqueeCursor.value = cursor
        resolve()
        return
      }

      const progress = steps / totalSteps
      const interval = Math.round(34 + progress * progress * 96)
      animationTimer = window.setTimeout(runStep, interval)
    }

    runStep()
  })

  if (ids.length > 1) {
    const backIndex = (targetIndex - 1 + ids.length) % ids.length
    animationActiveId.value = ids[backIndex]
    await wait(92)
  }

  animationActiveId.value = targetId
  await wait(180)
}

async function playZoneEliminationAnimation(targetId: string) {
  const ids = stageQuestionIds.value
  if (!ids.length) {
    animationActiveId.value = targetId
    return
  }

  if (ids.length === 1) {
    animationActiveId.value = targetId
    await wait(180)
    return
  }

  animationHint.value = '分区淘汰中...'

  let pool = [...ids]
  const maxRounds = 4

  for (let round = 1; round <= maxRounds && pool.length > 1; round += 1) {
    animationHint.value = `分区淘汰 第 ${round} 轮`

    const sweepSteps = Math.min(pool.length + 2, 16)
    const stepDelay = Math.max(28, 74 - round * 10)

    for (let step = 0; step < sweepSteps; step += 1) {
      const index = (step + round) % pool.length
      animationActiveId.value = pool[index]
      await wait(stepDelay)
    }

    if (pool.length <= 2) {
      break
    }

    const targetPos = pool.indexOf(targetId)
    const keepSize = Math.max(2, Math.ceil(pool.length / 2))
    const rawStart = targetPos - Math.floor(keepSize / 2)
    const start = Math.max(0, Math.min(rawStart, pool.length - keepSize))
    const nextPool = pool.slice(start, start + keepSize)

    if (!nextPool.includes(targetId)) {
      nextPool[Math.floor(nextPool.length / 2)] = targetId
    }

    pool = nextPool
  }

  animationHint.value = '锁定目标中...'
  const finalSteps = Math.max(6, pool.length * 3)
  for (let step = 0; step < finalSteps; step += 1) {
    animationActiveId.value = pool[step % pool.length]
    await wait(42)
  }

  animationActiveId.value = targetId
  await wait(180)
}

async function playFlashSnapAnimation(targetId: string) {
  const ids = stageQuestionIds.value
  if (!ids.length) {
    animationActiveId.value = targetId
    return
  }

  animationHint.value = '随机闪烁中...'

  const flashCount = Math.min(26, Math.max(14, Math.floor(ids.length * 1.35)))
  for (let tick = 0; tick < flashCount; tick += 1) {
    animationActiveId.value = pickRandomId(ids)
    const progress = tick / flashCount
    const delay = Math.round(26 + progress * 36)
    await wait(delay)
  }

  animationHint.value = '吸附锁定中...'
  const targetIndex = ids.findIndex((id) => id === targetId)
  if (targetIndex >= 0 && ids.length > 1) {
    const preIndex = (targetIndex - 1 + ids.length) % ids.length
    animationActiveId.value = ids[preIndex]
    await wait(88)
  }

  animationActiveId.value = targetId
  await wait(180)
}

async function playManualStopAnimation(mode: DrawAnimationMode, targetId: string) {
  const ids = stageQuestionIds.value
  if (!ids.length) {
    animationActiveId.value = targetId
    return
  }

  manualStopRequested.value = false
  manualStopArmed.value = true

  if (mode === 'direct') {
    animationHint.value = '已锁定题号，点击按钮停止'
    animationActiveId.value = targetId
    while (!manualStopRequested.value) {
      await waitManualStopOrDelay(100)
    }
  } else if (mode === 'flash_snap' || mode === 'random') {
    animationHint.value = '随机滚动中...（点击按钮停止）'
    const baseDelay = mode === 'flash_snap' ? 42 : 70
    while (!manualStopRequested.value) {
      animationActiveId.value = pickRandomId(ids)
      await waitManualStopOrDelay(baseDelay)
    }
  } else {
    animationHint.value = '跑马灯中...（点击按钮停止）'
    let cursor = marqueeCursor.value % ids.length
    const baseDelay = mode === 'marquee_ease' ? 56 : mode === 'zone_elimination' ? 44 : 82
    while (!manualStopRequested.value) {
      cursor = (cursor + 1) % ids.length
      marqueeCursor.value = cursor
      animationActiveId.value = ids[cursor]
      await waitManualStopOrDelay(baseDelay)
    }
  }

  manualStopArmed.value = false
  animationHint.value = '锁定目标中...'
  animationActiveId.value = targetId
  await wait(180)
}

async function playConfiguredAnimation(mode: DrawAnimationMode, targetId: string) {
  resetAnimationState()

  if (store.config.stopMode === 'manual') {
    await playManualStopAnimation(mode, targetId)
    return
  }

  if (mode === 'direct') {
    await playDirectAnimation(targetId)
    return
  }

  if (mode === 'random') {
    await playRandomAnimation(targetId)
    return
  }

  if (mode === 'marquee_ease') {
    await playMarqueeEaseAnimation(targetId)
    return
  }

  if (mode === 'zone_elimination') {
    await playZoneEliminationAnimation(targetId)
    return
  }

  if (mode === 'flash_snap') {
    await playFlashSnapAnimation(targetId)
    return
  }

  await playMarqueeAnimation(targetId)
}

function queueReveal() {
  clearRevealTimer()
  revealTimer = window.setTimeout(() => {
    store.revealQuestion()
  }, 1000)
}

async function handleDrawClick() {
  if (canStopDraw.value) {
    requestManualStop()
    return
  }

  if (!canStartDraw.value) {
    return
  }

  await store.startDraw()

  if (store.phase !== 'DRAWING_ANIMATION' || !store.animationTargetId) {
    return
  }

  try {
    await playConfiguredAnimation(store.config.animationMode, store.animationTargetId)
  } finally {
    if (store.phase === 'DRAWING_ANIMATION') {
      store.markAnimationDone()
      queueReveal()
    }
    resetManualStopState(false)
  }
}

async function handleQuestionAnswered() {
  await store.finishCurrentQuestion()
  clearRevealTimer()
  resetAnimationState()
}

async function handleStartNewSession() {
  await resetSession(false)
}

async function handleKeydown(event: KeyboardEvent) {
  if (event.key === ' ' && canDrawAction.value) {
    event.preventDefault()
    await handleDrawClick()
    return
  }

  if (event.key === 'Enter' && store.phase === 'QUESTION_OPEN') {
    event.preventDefault()
    await handleQuestionAnswered()
    return
  }

  if (event.key.toLowerCase() === 'r') {
    event.preventDefault()
    await resetSession(true)
  }
}
</script>

<template>
  <main class="home-stage" :style="currentThemeStyle">
    <div class="bg-overlay" />

    <div v-if="showLogo" class="corner-logo" :style="{ width: `${logoSize}px`, height: `${logoSize}px` }">
      <img :src="logoSrc" alt="logo" />
    </div>

    <header class="home-header">
      <h2>{{ store.config.titleText }}</h2>
      <div class="stats">
        <span>可抽 {{ store.availableCount }}</span>
        <span>总题 {{ store.totalCount }}</span>
        <span>已抽 {{ store.drawState.drawnQuestionIds.length }}</span>
        <span class="mode-tag">动画 {{ store.config.animationMode }}</span>
      </div>
    </header>

    <section class="stage-wrap">
      <div class="grid-shell">
        <div class="grid-board">
          <NumberGrid
            :questions="store.questions"
            :drawn-ids="store.drawState.drawnQuestionIds"
            :active-id="activeDisplayId"
            :rows="store.config.gridRows"
            :columns="store.config.gridColumns"
          />
        </div>
      </div>

      <div v-if="!store.questions.length" class="empty-tip">
        题库为空，请先到“题库页面”添加题目。
      </div>

      <div v-if="store.phase === 'DRAWING_ANIMATION'" class="floating-tip">{{ animationHint || '抽题中...' }}</div>
      <div v-if="store.phase === 'REVEAL_WAIT'" class="floating-tip">锁定题号，1 秒后展开题目...</div>

      <section class="action-panel">
        <button class="btn-cta" :class="{ drawing: isDrawingAction }" type="button" :disabled="!canDrawAction" @click="handleDrawClick">
          {{ drawButtonLabel }}
        </button>
      </section>

      <div v-if="store.phase === 'QUESTION_OPEN' && store.currentQuestion" class="question-mask" />

      <section v-if="store.phase === 'QUESTION_OPEN' && store.currentQuestion" class="question-float">
        <QuestionCard :question="store.currentQuestion" @answered="handleQuestionAnswered" />
      </section>

      <section v-if="store.phase === 'ALL_DONE'" class="done-float">
        <h3>本场题目已抽完</h3>
        <button class="btn-new-session" type="button" @click="handleStartNewSession">开始新一场</button>
      </section>

      <p class="hotkey">{{ hotkeyText }}</p>
      <p v-if="store.errorMessage" class="error">{{ store.errorMessage }}</p>
    </section>
  </main>
</template>

<style scoped>
.home-stage {
  --stage-downshift: clamp(18px, 3.8vh, 44px);
  position: relative;
  min-height: 100vh;
  padding: calc(10px + 3.2vh) 0 10px;
  overflow: hidden;
  color: #0f172a;
}

.bg-overlay {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at 20% 10%, rgba(90, 190, 255, 0.24), transparent 44%),
    radial-gradient(circle at 86% 90%, rgba(90, 190, 255, 0.18), transparent 40%),
    linear-gradient(180deg, rgba(255, 255, 255, 0.12), rgba(255, 255, 255, 0.55));
  pointer-events: none;
}

.corner-logo {
  position: fixed;
  top: clamp(32px, 4.4vh, 48px);
  left: calc(50vw - min(94vw, 1560px) / 2);
  z-index: 55;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.corner-logo img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  filter: drop-shadow(0 6px 12px rgba(15, 23, 42, 0.22));
}

.home-header,
.stage-wrap {
  position: relative;
  z-index: 2;
}

.home-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  margin-top: var(--stage-downshift);
  margin-bottom: 12px;
}

.home-header h2 {
  margin: 0;
  font-size: clamp(34px, 4vw, 40px);
  font-weight: 700;
  letter-spacing: 1.5px;
  line-height: 1.2;
  color: #0f172a;
  text-shadow: 0 10px 24px rgba(90, 190, 255, 0.24);
}

.stats {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: center;
}

.stats span {
  border-radius: 999px;
  padding: 8px 14px;
  font-size: 14px;
  font-weight: 600;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid #cde8ff;
  color: #334155;
}

.mode-tag {
  border-color: #5abeff;
  color: #0369a1;
}

.grid-shell {
  position: relative;
  z-index: 3;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 10px 0 14px;
}

.grid-board {
  width: min(94vw, 1560px);
  margin: 0 auto;
}

.stage-wrap {
  position: relative;
  width: min(1500px, 96vw);
  min-height: 74vh;
  margin: 0 auto;
  border-radius: 24px;
  border: 1px solid #bfe2ff;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.95), rgba(239, 247, 255, 0.95));
  box-shadow:
    0 30px 50px rgba(15, 23, 42, 0.12),
    0 0 0 6px rgba(90, 190, 255, 0.08) inset;
  padding: 26px 26px 168px;
}

.empty-tip {
  position: absolute;
  left: 20px;
  top: 18px;
  border-radius: 12px;
  padding: 9px 13px;
  display: inline-flex;
  background: #ffffff;
  border: 1px solid #fecaca;
  color: #b91c1c;
  z-index: 6;
}

.floating-tip {
  position: absolute;
  left: 50%;
  top: 16px;
  transform: translateX(-50%);
  text-align: center;
  padding: 10px 16px;
  border-radius: 12px;
  background: #eff7ff;
  border: 1px solid #cfe9ff;
  color: #0f172a;
  font-weight: 700;
  z-index: 6;
}

.action-panel {
  position: absolute;
  left: 50%;
  bottom: 54px;
  transform: translateX(-50%);
  z-index: 6;
}

.btn-cta {
  width: 240px;
  height: 64px;
  border: 1px solid rgba(90, 190, 255, 0.85);
  border-radius: 999px;
  background: linear-gradient(135deg, #43abff 0%, #5abeff 52%, #7dd1ff 100%);
  color: #ffffff;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: 1px;
  cursor: pointer;
  box-shadow:
    0 12px 24px rgba(90, 190, 255, 0.36),
    0 0 24px rgba(90, 190, 255, 0.45);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.btn-cta:hover {
  transform: translateY(-2px);
  box-shadow:
    0 16px 28px rgba(90, 190, 255, 0.44),
    0 0 30px rgba(90, 190, 255, 0.56);
}

.btn-cta:disabled {
  opacity: 0.56;
  cursor: not-allowed;
}

.btn-cta.drawing {
  animation: stage-pulse 0.85s ease-in-out infinite alternate;
}

.question-mask {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.25);
  backdrop-filter: blur(4px);
  z-index: 7;
}

.question-float {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  z-index: 8;
}

.done-float {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  border-radius: 18px;
  padding: 18px;
  min-width: 420px;
  border: 1px solid #d8ebff;
  background: #ffffff;
  box-shadow: 0 16px 36px rgba(15, 23, 42, 0.14);
  z-index: 8;
}

.btn-new-session {
  margin-top: 8px;
  height: 44px;
  border: none;
  border-radius: 999px;
  padding: 0 22px;
  background: #5abeff;
  color: #fff;
  font-weight: 700;
  cursor: pointer;
}

.hotkey {
  position: absolute;
  left: 50%;
  bottom: 4px;
  transform: translateX(-50%);
  margin: 0;
  text-align: center;
  font-size: 12px;
  color: #7b8794;
  background: rgba(255, 255, 255, 0.66);
  border: 1px solid rgba(196, 217, 239, 0.7);
  border-radius: 999px;
  padding: 6px 12px;
  z-index: 6;
}

.error {
  position: absolute;
  left: 18px;
  bottom: 18px;
  margin: 0;
  color: #dc2626;
  z-index: 6;
}

@keyframes stage-pulse {
  from {
    box-shadow:
      0 12px 24px rgba(90, 190, 255, 0.36),
      0 0 24px rgba(90, 190, 255, 0.45);
  }
  to {
    box-shadow:
      0 16px 34px rgba(90, 190, 255, 0.45),
      0 0 40px rgba(90, 190, 255, 0.62);
  }
}

@media (max-width: 920px) {
  .home-stage {
    --stage-downshift: clamp(10px, 2.4vh, 22px);
  }

  .corner-logo {
    top: 8px;
    left: 10px;
  }

  .home-header h2 {
    text-align: center;
    font-size: clamp(30px, 7vw, 46px);
    letter-spacing: 1px;
  }

  .stage-wrap {
    width: calc(100vw - 16px);
    min-height: 76vh;
    padding: 16px 10px 150px;
  }

  .action-panel {
    bottom: 44px;
  }

  .btn-cta {
    width: 220px;
  }

  .hotkey {
    width: calc(100% - 20px);
    font-size: 12px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .error {
    left: 12px;
    bottom: 42px;
  }
}
</style>