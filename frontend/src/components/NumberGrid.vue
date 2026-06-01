<script setup lang="ts">
import { computed } from 'vue'

import type { Question } from '../types/models'

const props = defineProps<{
  questions: Question[]
  drawnIds: string[]
  activeId?: string | null
  rows?: number
  columns?: number
}>()

const drawnSet = computed(() => new Set(props.drawnIds))

const resolvedRows = computed(() => {
  const value = Number(props.rows || 4)
  return Math.max(2, Math.min(12, Number.isFinite(value) ? Math.round(value) : 4))
})

const resolvedColumns = computed(() => {
  const value = Number(props.columns || 6)
  return Math.max(2, Math.min(12, Number.isFinite(value) ? Math.round(value) : 6))
})

const gridStyle = computed(() => {
  const cardMinHeight = Math.max(72, Math.min(138, Math.floor(560 / resolvedRows.value)))
  return {
    gridTemplateColumns: `repeat(${resolvedColumns.value}, minmax(0, 1fr))`,
    '--card-min-height': `${cardMinHeight}px`,
  }
})
</script>

<template>
  <section class="number-grid" :style="gridStyle">
    <div
      v-for="(item, index) in questions"
      :key="item.id"
      class="number-item"
      :class="{
        drawn: drawnSet.has(item.id),
        active: activeId === item.id,
      }"
      :title="`题号 ${item.id}`"
    >
      <span class="index">{{ index + 1 }}</span>
      <span v-if="drawnSet.has(item.id)" class="drawn-badge">已抽</span>
    </div>
  </section>
</template>

<style scoped>
.number-grid {
  display: grid;
  gap: 14px;
}

.number-item {
  position: relative;
  min-height: var(--card-min-height);
  border-radius: 18px;
  border: 1px solid #c9e8ff;
  background: linear-gradient(180deg, #ffffff 0%, #f4faff 100%);
  display: grid;
  place-content: center;
  box-shadow:
    0 8px 20px rgba(90, 190, 255, 0.14),
    0 0 0 1px rgba(255, 255, 255, 0.8) inset;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease, opacity 0.2s ease;
  overflow: hidden;
}

.number-item:hover {
  transform: translateY(-3px);
  border-color: #8ed2ff;
  box-shadow:
    0 14px 26px rgba(90, 190, 255, 0.22),
    0 0 0 1px rgba(255, 255, 255, 0.9) inset;
}

.number-item .index {
  font-size: clamp(28px, 2.3vw, 40px);
  font-weight: 800;
  color: #0f172a;
  line-height: 1;
  letter-spacing: 0.5px;
}

.number-item.drawn {
  opacity: 0.56;
  border-color: #cbd5e1;
  background: #e2e8f0;
  box-shadow: none;
  pointer-events: none;
}

.number-item.drawn .index {
  color: #94a3b8;
}

.drawn-badge {
  position: absolute;
  top: 8px;
  right: 8px;
  border-radius: 999px;
  background: rgba(15, 23, 42, 0.76);
  color: #f8fafc;
  padding: 3px 8px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 1px;
}

.number-item.active {
  opacity: 1;
  filter: none;
  pointer-events: auto;
  border-color: #3ea8ff;
  background: linear-gradient(135deg, #3ea8ff, #5abeff, #88d0ff);
  box-shadow:
    0 0 0 4px rgba(90, 190, 255, 0.22),
    0 0 30px rgba(90, 190, 255, 0.45);
  animation: pulse 0.6s ease-in-out infinite alternate;
}

.number-item.active .index {
  color: #ffffff;
}

.number-item.active .drawn-badge {
  background: rgba(255, 255, 255, 0.22);
}

@keyframes pulse {
  from {
    transform: scale(1);
  }
  to {
    transform: scale(1.04);
  }
}

@media (max-width: 920px) {
  .number-grid {
    gap: 10px;
  }

  .number-item {
    border-radius: 14px;
  }

  .number-item .index {
    font-size: 24px;
  }
}
</style>