<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { useDrawStore } from '../stores/drawStore'
import type { Question } from '../types/models'

const store = useDrawStore()
const router = useRouter()

const statusText = ref('')
const query = ref('')
const selectedType = ref('all')

const showImportModal = ref(false)
const importJsonText = ref('')
const importMerge = ref(true)

const typeLabelMap: Record<string, string> = {
  single: '单选题',
  multiple: '多选题',
  judge: '判断题',
  short: '简答题',
}

onMounted(async () => {
  await store.loadQuestions()
})

const typeFilters = computed(() => {
  const bucket = new Map<string, number>()

  store.questions.forEach((item) => {
    bucket.set(item.type, (bucket.get(item.type) ?? 0) + 1)
  })

  return Array.from(bucket.entries())
    .sort(([left], [right]) => left.localeCompare(right))
    .map(([value, count]) => ({
      value,
      label: resolveTypeLabel(value),
      count,
    }))
})

const filteredQuestions = computed(() => {
  const keyword = query.value.trim().toLowerCase()

  return store.questions.filter((item) => {
    const matchType = selectedType.value === 'all' || item.type === selectedType.value
    if (!matchType) {
      return false
    }

    if (!keyword) {
      return true
    }

    return (
      item.id.toLowerCase().includes(keyword) ||
      item.type.toLowerCase().includes(keyword) ||
      item.stem.toLowerCase().includes(keyword)
    )
  })
})

watch(typeFilters, (filters) => {
  if (selectedType.value === 'all') {
    return
  }
  if (!filters.some((item) => item.value === selectedType.value)) {
    selectedType.value = 'all'
  }
})

function resolveTypeLabel(type: string) {
  return typeLabelMap[type] ?? type
}

function goCreateQuestion() {
  router.push({ name: 'question-create' })
}

function goQuestionDetail(id: string) {
  router.push({ name: 'question-detail', params: { id } })
}

async function removeQuestion(id: string) {
  const confirmed = window.confirm(`确认删除题目 ${id} 吗？`)
  if (!confirmed) {
    return
  }
  await store.deleteQuestion(id)
  statusText.value = `题目 ${id} 已删除`
}

function openImportModal() {
  showImportModal.value = true
}

function closeImportModal() {
  showImportModal.value = false
}

async function handleImportJson() {
  statusText.value = ''
  try {
    const payload = JSON.parse(importJsonText.value) as Question[]
    await store.importQuestionJson(payload, importMerge.value)
    statusText.value = `导入成功，共 ${payload.length} 条`
    importJsonText.value = ''
    closeImportModal()
  } catch (error) {
    statusText.value = 'JSON 格式错误或导入失败'
  }
}

async function handleImportFile(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) {
    return
  }
  await store.importQuestionFile(file)
  statusText.value = `文件导入成功：${file.name}`
  target.value = ''
  closeImportModal()
}
</script>

<template>
  <main class="question-bank-page">
    <section class="toolbar panel">
      <div class="toolbar-left">
        <button class="btn primary" type="button" @click="goCreateQuestion">新增题目</button>
        <button class="btn" type="button" @click="openImportModal">导入题目</button>
      </div>
      <div class="toolbar-right">
        <label class="search-box">
          <input v-model="query" type="text" placeholder="搜索题号 / 题型 / 题干" />
        </label>
        <label class="type-filter">
          <select v-model="selectedType">
            <option value="all">全部题型</option>
            <option v-for="item in typeFilters" :key="item.value" :value="item.value">
              {{ item.label }}（{{ item.count }}）
            </option>
          </select>
        </label>
      </div>
    </section>

    <section class="cards-wrap">
      <article
        v-for="item in filteredQuestions"
        :key="item.id"
        class="question-card panel"
        role="button"
        tabindex="0"
        @click="goQuestionDetail(item.id)"
        @keydown.enter.prevent="goQuestionDetail(item.id)"
        @keydown.space.prevent="goQuestionDetail(item.id)"
      >
        <header class="card-head">
          <strong>{{ item.id }}</strong>
          <span class="type">{{ resolveTypeLabel(item.type) }}</span>
        </header>

        <p class="stem">{{ item.stem }}</p>

        <div class="meta-row">
          <span class="tag">{{ item.enabled ? '已启用' : '已停用' }}</span>
          <span class="tag">权重 {{ item.weight }}</span>
        </div>

        <div class="actions">
          <button class="btn" type="button" @click.stop="goQuestionDetail(item.id)">进入详情</button>
          <button class="btn danger" type="button" @click.stop="removeQuestion(item.id)">删除</button>
        </div>
      </article>

      <div v-if="!filteredQuestions.length" class="empty-panel panel">没有匹配题目</div>
    </section>

    <p class="status">{{ statusText }}</p>

    <div v-if="showImportModal" class="modal-mask" @click.self="closeImportModal">
      <section class="modal-panel">
        <h3>导入题目</h3>

        <label class="switch">
          <input v-model="importMerge" type="checkbox" />
          <span>合并导入（关闭后将覆盖现有题库）</span>
        </label>

        <label>
          JSON 文本导入
          <textarea
            v-model="importJsonText"
            rows="8"
            placeholder='[{"id":"Q001","type":"single","stem":"...","options":["A","B"],"answer":"A","enabled":true,"weight":1}]'
          />
        </label>

        <div class="actions">
          <button class="btn primary" type="button" @click="handleImportJson">导入 JSON 文本</button>
          <label class="btn file-btn">
            导入 JSON 文件
            <input hidden accept=".json" type="file" @change="handleImportFile" />
          </label>
          <button class="btn" type="button" @click="closeImportModal">关闭</button>
        </div>
      </section>
    </div>
  </main>
</template>

<style scoped>
.question-bank-page {
  display: grid;
  gap: 14px;
}

.panel {
  background: #fff;
  border-radius: 14px;
  border: 1px solid #d9ecff;
  padding: 14px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.toolbar-left {
  display: flex;
  gap: 10px;
  align-items: center;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.search-box {
  min-width: 280px;
}

.type-filter {
  min-width: 180px;
}

.type-filter select {
  width: 100%;
}

.search-box input {
  width: 100%;
}

.cards-wrap {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}

.question-card {
  display: grid;
  gap: 10px;
  cursor: pointer;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}

.question-card:hover {
  transform: translateY(-2px);
  border-color: #8fd2ff;
  box-shadow: 0 8px 18px rgba(90, 190, 255, 0.18);
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.type {
  font-size: 12px;
  color: #475569;
}

.stem {
  margin: 0;
  color: #0f172a;
  line-height: 1.45;
  min-height: 44px;
}

.meta-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.tag {
  font-size: 12px;
  border-radius: 999px;
  padding: 4px 8px;
  background: #eff7ff;
  color: #0f172a;
  border: 1px solid #cfe9ff;
}

label {
  display: grid;
  gap: 6px;
  font-size: 14px;
}

input,
textarea,
select {
  border: 1px solid #c2e4ff;
  border-radius: 8px;
  padding: 8px 10px;
  font-size: 14px;
  background: #fff;
}

.switch {
  display: flex;
  align-items: center;
  gap: 10px;
}

.actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.btn {
  border: none;
  border-radius: 10px;
  padding: 8px 12px;
  background: #eff7ff;
  cursor: pointer;
}

.btn.primary {
  color: #fff;
  background: #5abeff;
}

.btn.danger {
  color: #fff;
  background: #dc2626;
}

.file-btn {
  position: relative;
  overflow: hidden;
}

.empty-panel {
  text-align: center;
  color: #64748b;
  padding: 22px 12px;
}

.status {
  color: #334155;
  min-height: 22px;
}

.modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.42);
  display: grid;
  place-items: center;
  z-index: 80;
  padding: 16px;
}

.modal-panel {
  width: min(920px, 100%);
  max-height: calc(100vh - 32px);
  overflow: auto;
  border-radius: 14px;
  border: 1px solid #d9ecff;
  background: #fff;
  padding: 16px;
  display: grid;
  gap: 12px;
}

.modal-panel h3 {
  margin: 0;
}

@media (max-width: 760px) {
  .toolbar-right {
    width: 100%;
  }

  .search-box,
  .type-filter {
    min-width: 100%;
  }
}
</style>