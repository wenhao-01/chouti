<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { useDrawStore } from '../stores/drawStore'
import type { DrawAnimationMode, DrawStopMode } from '../types/models'

const LOGO_MIN_SIZE = 24
const LOGO_MAX_SIZE = 140
const LOGO_DEFAULT_SIZE = 56
const LOGO_MAX_BYTES = 2 * 1024 * 1024

const store = useDrawStore()

const saving = ref(false)
const statusText = ref('')

const form = reactive({
  optionShuffle: true,
  animationMode: 'marquee' as DrawAnimationMode,
  stopMode: 'auto' as DrawStopMode,
  titleText: '知识竞赛抽题系统',
  drawButtonText: '开始抽题',
  gridRows: 4,
  gridColumns: 6,
  backgroundType: 'color' as 'color' | 'gradient' | 'image',
  backgroundValue: '#ffffff',
  logoUrl: '',
  logoEnabled: true,
  logoSize: LOGO_DEFAULT_SIZE,
})

onMounted(async () => {
  await store.refreshSnapshot()
  hydrateForm()
})

function hydrateForm() {
  form.optionShuffle = store.config.optionShuffle
  form.animationMode = store.config.animationMode
  form.stopMode = store.config.stopMode || 'auto'
  form.titleText = store.config.titleText || '知识竞赛抽题系统'
  form.drawButtonText = store.config.drawButtonText || '开始抽题'
  form.gridRows = Number(store.config.gridRows || 4)
  form.gridColumns = Number(store.config.gridColumns || 6)
  form.backgroundType = store.config.theme.backgroundType
  form.backgroundValue = store.config.theme.backgroundValue
  form.logoUrl = store.config.theme.logoUrl || ''
  form.logoEnabled = store.config.theme.logoEnabled !== false
  form.logoSize = normalizeLogoSize(store.config.theme.logoSize)
}

function normalizeGridValue(value: number, fallback: number) {
  if (!Number.isFinite(value)) {
    return fallback
  }
  return Math.max(2, Math.min(12, Math.round(value)))
}

function normalizeLogoSize(value: unknown) {
  const number = Number(value)
  if (!Number.isFinite(number)) {
    return LOGO_DEFAULT_SIZE
  }
  return Math.max(LOGO_MIN_SIZE, Math.min(LOGO_MAX_SIZE, Math.round(number)))
}

function readFileAsDataUrl(file: File) {
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        resolve(reader.result)
        return
      }
      reject(new Error('文件读取失败'))
    }
    reader.onerror = () => reject(new Error('文件读取失败'))
    reader.readAsDataURL(file)
  })
}

async function handleLogoFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) {
    return
  }

  const lowerName = file.name.toLowerCase()
  const isSupported = lowerName.endsWith('.png') || lowerName.endsWith('.ico')
  if (!isSupported) {
    statusText.value = 'Logo 仅支持 PNG / ICO'
    target.value = ''
    return
  }

  if (file.size > LOGO_MAX_BYTES) {
    statusText.value = 'Logo 文件过大，请控制在 2MB 以内'
    target.value = ''
    return
  }

  try {
    const dataUrl = await readFileAsDataUrl(file)
    form.logoUrl = dataUrl
    form.logoEnabled = true
    statusText.value = `Logo 已加载：${file.name}`
  } catch (error) {
    statusText.value = 'Logo 读取失败，请重试'
  } finally {
    target.value = ''
  }
}

function clearLogo() {
  form.logoUrl = ''
  form.logoEnabled = false
  statusText.value = 'Logo 已清除'
}

async function saveAll() {
  saving.value = true
  statusText.value = ''

  try {
    await store.saveConfig({
      selectedQuestionIds: [],
      optionShuffle: form.optionShuffle,
      animationMode: form.animationMode,
      stopMode: form.stopMode,
      titleText: form.titleText.trim() || '知识竞赛抽题系统',
      drawButtonText: form.drawButtonText.trim() || '开始抽题',
      gridRows: normalizeGridValue(form.gridRows, 4),
      gridColumns: normalizeGridValue(form.gridColumns, 6),
      theme: {
        backgroundType: form.backgroundType,
        backgroundValue: form.backgroundValue,
        logoUrl: form.logoUrl,
        logoEnabled: form.logoEnabled,
        logoSize: normalizeLogoSize(form.logoSize),
      },
    })

    await store.refreshSnapshot()
    hydrateForm()
    statusText.value = '配置已保存'
  } catch (error) {
    statusText.value = '保存失败，请检查后端服务'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <main class="config-page">
    <section class="panel">
      <h2>抽题基础配置</h2>

      <div class="theme-grid two">
        <label>
          页面标题文案
          <input v-model="form.titleText" type="text" placeholder="例如：知识竞赛抽题系统" />
        </label>

        <label>
          开始按钮文案
          <input v-model="form.drawButtonText" type="text" placeholder="例如：开始抽题" />
        </label>
      </div>

      <div class="theme-grid two">
        <label>
          题号墙行数（2-12）
          <input v-model.number="form.gridRows" type="number" min="2" max="12" step="1" />
        </label>

        <label>
          题号墙列数（2-12）
          <input v-model.number="form.gridColumns" type="number" min="2" max="12" step="1" />
        </label>
      </div>

      <label class="switch">
        <input v-model="form.optionShuffle" type="checkbox" />
        <span>启用选项随机</span>
      </label>

      <label>
        抽题动画
        <select v-model="form.animationMode">
          <option value="marquee_ease">变速跑马灯（推荐）</option>
          <option value="zone_elimination">分区淘汰</option>
          <option value="flash_snap">随机闪烁吸附</option>
          <option value="marquee">跑马灯（经典）</option>
          <option value="random">随机滚动（经典）</option>
          <option value="direct">直接揭晓</option>
        </select>
      </label>

      <label>
        停止方式
        <select v-model="form.stopMode">
          <option value="auto">自动停止</option>
          <option value="manual">点击停止（再次点击按钮）</option>
        </select>
      </label>

      <div class="theme-grid">
        <label>
          背景类型
          <select v-model="form.backgroundType">
            <option value="color">纯色</option>
            <option value="gradient">渐变</option>
            <option value="image">图片</option>
          </select>
        </label>

        <label>
          背景值（颜色值 / CSS 渐变 / 图片 URL）
          <input v-model="form.backgroundValue" type="text" />
        </label>
      </div>

      <section class="logo-panel">
        <h3>左上角 Logo</h3>

        <label class="switch">
          <input v-model="form.logoEnabled" type="checkbox" />
          <span>显示 Logo</span>
        </label>

        <div class="theme-grid two">
          <label>
            上传 Logo（PNG / ICO，2MB 内）
            <input
              class="file-input"
              type="file"
              accept=".png,.ico,image/png,image/x-icon,image/vnd.microsoft.icon"
              @change="handleLogoFileChange"
            />
          </label>

          <label>
            Logo 大小（{{ form.logoSize }}px）
            <input v-model.number="form.logoSize" type="range" :min="LOGO_MIN_SIZE" :max="LOGO_MAX_SIZE" step="1" />
          </label>
        </div>

        <label>
          Logo 大小数值
          <input v-model.number="form.logoSize" type="number" :min="LOGO_MIN_SIZE" :max="LOGO_MAX_SIZE" step="1" />
        </label>

        <div class="logo-preview-wrap">
          <div class="logo-preview-box">
            <img v-if="form.logoUrl" :src="form.logoUrl" :style="{ width: `${normalizeLogoSize(form.logoSize)}px` }" alt="logo-preview" />
            <span v-else>未上传 Logo</span>
          </div>
          <button class="btn" type="button" @click="clearLogo">清除 Logo</button>
        </div>
      </section>
    </section>

    <section class="footer">
      <button class="btn primary" type="button" :disabled="saving" @click="saveAll">
        {{ saving ? '保存中...' : '保存配置' }}
      </button>
      <span>{{ statusText }}</span>
    </section>
  </main>
</template>

<style scoped>
.config-page {
  display: grid;
  gap: 14px;
}

.panel {
  background: #fff;
  border-radius: 14px;
  padding: 16px;
  border: 1px solid #d9ecff;
}

h2 {
  margin-top: 0;
  color: #0f172a;
}

.theme-grid {
  display: grid;
  gap: 10px;
}

.theme-grid.two {
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
}

label {
  display: grid;
  gap: 6px;
  font-size: 14px;
  color: #334155;
}

input,
select {
  height: 38px;
  border-radius: 8px;
  border: 1px solid #c2e4ff;
  padding: 0 10px;
  background: #fff;
}

input:focus,
select:focus {
  outline: 2px solid rgba(90, 190, 255, 0.24);
  border-color: #5abeff;
}

.file-input {
  padding: 6px 8px;
}

.switch {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 10px 0;
}

.switch input {
  width: 18px;
  height: 18px;
}

.logo-panel {
  margin-top: 14px;
  border: 1px solid #d9ecff;
  border-radius: 12px;
  padding: 12px;
  display: grid;
  gap: 10px;
  background: #f9fcff;
}

.logo-panel h3 {
  margin: 0;
  font-size: 16px;
}

.logo-preview-wrap {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.logo-preview-box {
  width: 180px;
  height: 120px;
  border: 1px dashed #b8dfff;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #ffffff;
  color: #64748b;
}

.logo-preview-box img {
  display: block;
  max-width: 100%;
  height: auto;
  object-fit: contain;
}

.footer {
  display: flex;
  align-items: center;
  gap: 12px;
  color: #334155;
}

.btn {
  border: none;
  border-radius: 10px;
  padding: 10px 16px;
  cursor: pointer;
  background: #eff7ff;
}

.btn.primary {
  color: #fff;
  background: #5abeff;
}
</style>