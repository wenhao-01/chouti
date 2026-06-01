<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'

import { useDrawStore } from './stores/drawStore'

const store = useDrawStore()
const route = useRoute()
const navCollapsed = ref(false)

const isDrawRoute = computed(() => route.name === 'draw')

function toggleNavCollapse() {
  navCollapsed.value = !navCollapsed.value
}

function requestResetSession() {
  const confirmed = window.confirm('确认重置本场抽题记录？')
  if (!confirmed) {
    return
  }
  window.dispatchEvent(new CustomEvent('draw:reset-session'))
}

onMounted(async () => {
  await store.refreshSnapshot()
})
</script>

<template>
  <div class="layout">
    <nav class="menu-list" :class="{ collapsed: navCollapsed }" aria-label="主导航">
      <div v-if="!navCollapsed" class="menu-items">
        <RouterLink to="/draw" class="menu-btn" aria-label="抽题主页面" title="抽题主页面">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M3 11.4L12 4l9 7.4V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1v-8.6z" />
          </svg>
        </RouterLink>

        <RouterLink to="/question-bank" class="menu-btn" aria-label="题库管理" title="题库管理">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M5 4h11a2 2 0 0 1 2 2v14H7a2 2 0 0 0-2 2V4z" />
            <path d="M7 6h11v14H7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
            <path d="M10 10h5M10 13h5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
          </svg>
        </RouterLink>

        <RouterLink to="/draw-config" class="menu-btn" aria-label="抽题配置" title="抽题配置">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M19.14 12.94a7.43 7.43 0 0 0 .05-.94 7.43 7.43 0 0 0-.05-.94l2.03-1.58a.5.5 0 0 0 .12-.63l-1.92-3.32a.5.5 0 0 0-.6-.22l-2.39.96a7.33 7.33 0 0 0-1.63-.94l-.36-2.54a.5.5 0 0 0-.5-.43h-3.84a.5.5 0 0 0-.5.43l-.36 2.54c-.58.23-1.12.54-1.63.94l-2.39-.96a.5.5 0 0 0-.6.22L2.7 8.85a.5.5 0 0 0 .12.63l2.03 1.58a7.43 7.43 0 0 0-.05.94 7.43 7.43 0 0 0 .05.94L2.82 14.52a.5.5 0 0 0-.12.63l1.92 3.32a.5.5 0 0 0 .6.22l2.39-.96c.5.4 1.05.71 1.63.94l.36 2.54a.5.5 0 0 0 .5.43h3.84a.5.5 0 0 0 .5-.43l.36-2.54c.58-.23 1.12-.54 1.63-.94l2.39.96a.5.5 0 0 0 .6-.22l1.92-3.32a.5.5 0 0 0-.12-.63l-2.03-1.58zM12 15.4A3.4 3.4 0 1 1 12 8.6a3.4 3.4 0 0 1 0 6.8z" />
          </svg>
        </RouterLink>

        <template v-if="isDrawRoute">
          <span class="sep" aria-hidden="true">|</span>

          <button class="menu-btn action-btn" type="button" aria-label="重置本场" title="重置本场" @click="requestResetSession">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 5a7 7 0 1 1-6.8 8.6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
              <path d="M4 4v5h5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
        </template>
      </div>

      <button
        class="collapse-btn"
        type="button"
        :aria-label="navCollapsed ? '展开导航' : '收起导航'"
        :title="navCollapsed ? '展开导航' : '收起导航'"
        @click="toggleNavCollapse"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            :d="navCollapsed ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </button>
    </nav>

    <section class="content" :class="{ 'draw-layout': isDrawRoute }">
      <RouterView />
    </section>
  </div>
</template>

<style scoped>
.layout {
  min-height: 100vh;
  background: #ffffff;
  color: #0f172a;
}

.menu-list {
  position: fixed;
  top: 14px;
  right: 16px;
  z-index: 1000;
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  transition: right 0.18s ease;
}

.menu-list.collapsed {
  right: 4px;
}

.menu-items {
  position: relative;
  z-index: 1;
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.menu-btn {
  position: relative;
  z-index: 1;
  pointer-events: auto;
  width: 34px;
  height: 34px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  color: #5abeff;
  border-radius: 10px;
  border: 1px solid #c7e7ff;
  background: #ffffff;
  cursor: pointer;
  transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease, color 0.18s ease;
}

.menu-btn svg {
  width: 16px;
  height: 16px;
  fill: currentColor;
}

.menu-btn:hover {
  transform: translateY(-1px);
  border-color: #5abeff;
  box-shadow: 0 4px 12px rgba(90, 190, 255, 0.28);
}

.menu-btn.router-link-active {
  color: #ffffff;
  background: #5abeff;
  border-color: #5abeff;
  box-shadow: 0 6px 16px rgba(90, 190, 255, 0.34);
}

.action-btn svg {
  fill: none;
  stroke: currentColor;
}

.collapse-btn {
  position: relative;
  z-index: 1;
  pointer-events: auto;
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  border: none;
  outline: none;
  box-shadow: none;
  background: transparent;
  color: #5abeff;
  cursor: pointer;
}

.collapse-btn:focus,
.collapse-btn:focus-visible {
  outline: none;
  box-shadow: none;
}

.collapse-btn svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
}

.sep {
  color: #9ca3af;
  font-weight: 600;
  line-height: 1;
}

.content {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px 24px 28px;
}

.content.draw-layout {
  max-width: 100%;
  padding: 10px 14px 18px;
}

:deep(.panel),
:deep(.question-bank-page),
:deep(.config-page) {
  color: #0f172a;
}

@media (max-width: 900px) {
  .menu-list {
    right: 10px;
    top: 10px;
    gap: 6px;
  }

  .menu-list.collapsed {
    right: 2px;
  }

  .menu-items {
    gap: 6px;
  }

  .sep {
    display: none;
  }

  .content {
    padding: 16px 12px 20px;
  }
}
</style>