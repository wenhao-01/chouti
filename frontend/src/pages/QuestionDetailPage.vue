<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useDrawStore } from '../stores/drawStore'
import type { Question } from '../types/models'

const QUESTION_TYPE_OPTIONS = [
  { value: 'single', label: '单选题' },
  { value: 'multiple', label: '多选题' },
  { value: 'judge', label: '判断题' },
  { value: 'short', label: '简答题' },
] as const

type QuestionType = (typeof QUESTION_TYPE_OPTIONS)[number]['value']

const store = useDrawStore()
const route = useRoute()
const router = useRouter()

const loading = ref(true)
const statusText = ref('')

const form = reactive({
  id: '',
  type: 'single' as QuestionType,
  stem: '',
  optionsText: '',
  singleAnswer: '',
  multipleAnswers: [] as string[],
  judgeAnswer: '正确',
  shortAnswer: '',
  enabled: true,
  weight: 1,
})

const isCreateMode = computed(() => route.name === 'question-create')
const routeQuestionId = computed(() => String(route.params.id ?? ''))
const pageTitle = computed(() => (isCreateMode.value ? '新增题目' : `编辑题目 ${form.id}`))

const optionItems = computed(() => {
  const seen = new Set<string>()
  const list = form.optionsText
    .split(/\r?\n/)
    .map((item) => item.trim())
    .filter((item) => {
      if (!item) {
        return false
      }
      if (seen.has(item)) {
        return false
      }
      seen.add(item)
      return true
    })
  return list
})

const showOptionEditor = computed(() => form.type === 'single' || form.type === 'multiple')
const isSingleType = computed(() => form.type === 'single')
const isMultipleType = computed(() => form.type === 'multiple')
const isJudgeType = computed(() => form.type === 'judge')
const isShortType = computed(() => form.type === 'short')

function isKnownType(type: string): type is QuestionType {
  return QUESTION_TYPE_OPTIONS.some((item) => item.value === type)
}

function resetForm() {
  form.id = ''
  form.type = 'single'
  form.stem = ''
  form.optionsText = ''
  form.singleAnswer = ''
  form.multipleAnswers = []
  form.judgeAnswer = '正确'
  form.shortAnswer = ''
  form.enabled = true
  form.weight = 1
}

function hydrateFormByQuestion(question: Question) {
  const type = isKnownType(question.type) ? question.type : 'single'

  form.id = question.id
  form.type = type
  form.stem = question.stem
  form.optionsText = question.options.join('\n')
  form.singleAnswer = ''
  form.multipleAnswers = []
  form.judgeAnswer = '正确'
  form.shortAnswer = ''
  form.enabled = question.enabled
  form.weight = question.weight

  if (type === 'multiple') {
    const multipleAnswer = Array.isArray(question.answer)
      ? question.answer
      : String(question.answer)
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean)
    form.multipleAnswers = multipleAnswer
    return
  }

  if (type === 'judge') {
    const raw = Array.isArray(question.answer) ? String(question.answer[0] ?? '') : String(question.answer)
    form.judgeAnswer = raw === '错误' ? '错误' : '正确'
    return
  }

  if (type === 'short') {
    form.shortAnswer = Array.isArray(question.answer) ? question.answer.join('，') : String(question.answer)
    return
  }

  form.singleAnswer = Array.isArray(question.answer) ? String(question.answer[0] ?? '') : String(question.answer)
}

function findCurrentQuestion() {
  return store.questions.find((item) => item.id === routeQuestionId.value) ?? null
}

function syncPageByRoute() {
  statusText.value = ''

  if (isCreateMode.value) {
    resetForm()
    loading.value = false
    return
  }

  const current = findCurrentQuestion()
  if (!current) {
    statusText.value = `未找到题目 ${routeQuestionId.value}`
    loading.value = false
    return
  }

  hydrateFormByQuestion(current)
  loading.value = false
}

function buildAnswerByType() {
  if (isSingleType.value) {
    return form.singleAnswer.trim()
  }

  if (isMultipleType.value) {
    return form.multipleAnswers
  }

  if (isJudgeType.value) {
    return form.judgeAnswer
  }

  return form.shortAnswer.trim()
}

function buildPayload(): Question | null {
  const id = form.id.trim()
  const stem = form.stem.trim()

  if (!id || !stem) {
    statusText.value = '题号和题干不能为空'
    return null
  }

  const options = showOptionEditor.value ? optionItems.value : form.type === 'judge' ? ['正确', '错误'] : []

  if (showOptionEditor.value && options.length < 2) {
    statusText.value = '选择题至少要有 2 个选项'
    return null
  }

  if (isSingleType.value && !form.singleAnswer.trim()) {
    statusText.value = '请设置单选题答案'
    return null
  }

  if (isMultipleType.value && !form.multipleAnswers.length) {
    statusText.value = '请至少选择一个多选答案'
    return null
  }

  if (isShortType.value && !form.shortAnswer.trim()) {
    statusText.value = '请填写简答题答案'
    return null
  }

  const answer = buildAnswerByType()

  return {
    id,
    type: form.type,
    stem,
    options,
    answer,
    enabled: form.enabled,
    weight: Math.max(0, Number(form.weight) || 0),
  }
}

async function saveQuestion() {
  statusText.value = ''
  const payload = buildPayload()
  if (!payload) {
    return
  }

  await store.upsertQuestion(payload)
  statusText.value = isCreateMode.value ? '题目已新增' : '题目已更新'

  if (isCreateMode.value) {
    await router.replace({ name: 'question-detail', params: { id: payload.id } })
    return
  }

  await store.loadQuestions()
}

async function deleteCurrentQuestion() {
  if (isCreateMode.value || !form.id) {
    return
  }

  const confirmed = window.confirm(`确认删除题目 ${form.id} 吗？`)
  if (!confirmed) {
    return
  }

  await store.deleteQuestion(form.id)
  await router.replace({ name: 'question-bank' })
}

function backToQuestionBank() {
  router.push({ name: 'question-bank' })
}

function toggleMultipleAnswer(option: string, checked: boolean) {
  if (checked) {
    if (!form.multipleAnswers.includes(option)) {
      form.multipleAnswers = [...form.multipleAnswers, option]
    }
    return
  }

  form.multipleAnswers = form.multipleAnswers.filter((item) => item !== option)
}

function handleMultipleOptionChange(option: string, event: Event) {
  const target = event.target as HTMLInputElement | null
  toggleMultipleAnswer(option, Boolean(target?.checked))
}

watch(
  () => form.type,
  () => {
    if (isSingleType.value && optionItems.value.length && !optionItems.value.includes(form.singleAnswer)) {
      form.singleAnswer = optionItems.value[0]
    }

    if (isMultipleType.value) {
      form.multipleAnswers = form.multipleAnswers.filter((item) => optionItems.value.includes(item))
    }

    if (isJudgeType.value && form.judgeAnswer !== '错误') {
      form.judgeAnswer = '正确'
    }
  },
)

watch(optionItems, (options) => {
  if (isSingleType.value) {
    if (!options.length) {
      form.singleAnswer = ''
      return
    }
    if (!options.includes(form.singleAnswer)) {
      form.singleAnswer = options[0]
    }
  }

  if (isMultipleType.value) {
    form.multipleAnswers = form.multipleAnswers.filter((item) => options.includes(item))
  }
})

watch(
  () => route.fullPath,
  () => {
    syncPageByRoute()
  },
)

onMounted(async () => {
  await store.loadQuestions()
  syncPageByRoute()
})
</script>

<template>
  <main class="question-detail-page">
    <section class="panel form-panel">
      <header class="head-row">
        <h2>{{ pageTitle }}</h2>
        <div class="head-actions">
          <button class="btn" type="button" @click="backToQuestionBank">返回题库</button>
          <button v-if="!isCreateMode" class="btn danger" type="button" @click="deleteCurrentQuestion">删除题目</button>
        </div>
      </header>

      <div v-if="loading" class="loading">加载中...</div>

      <div v-else class="grid-two">
        <label>
          题号
          <input v-model="form.id" :disabled="!isCreateMode" type="text" placeholder="例如 Q001" />
        </label>

        <label>
          题型
          <select v-model="form.type">
            <option v-for="item in QUESTION_TYPE_OPTIONS" :key="item.value" :value="item.value">{{ item.label }}</option>
          </select>
        </label>

        <label class="full">
          题干
          <textarea v-model="form.stem" rows="3" />
        </label>

        <label v-if="showOptionEditor" class="full">
          选项（每行一个）
          <textarea v-model="form.optionsText" rows="6" placeholder="例如：\nA\nB\nC\nD" />
        </label>

        <section class="answer-panel full">
          <h3>答案编辑</h3>

          <div v-if="isSingleType" class="answer-block">
            <p class="hint">先维护上方选项，再在这里选择正确答案。</p>
            <select v-model="form.singleAnswer" :disabled="!optionItems.length">
              <option value="" disabled>请选择答案</option>
              <option v-for="option in optionItems" :key="option" :value="option">{{ option }}</option>
            </select>
          </div>

          <div v-else-if="isMultipleType" class="answer-block multi-list">
            <p class="hint">可多选答案。</p>
            <label v-for="option in optionItems" :key="option" class="check-item">
              <input
                :checked="form.multipleAnswers.includes(option)"
                type="checkbox"
                @change="handleMultipleOptionChange(option, $event)"
              />
              <span>{{ option }}</span>
            </label>
            <p v-if="!optionItems.length" class="hint">请先填写选项。</p>
          </div>

          <div v-else-if="isJudgeType" class="answer-block judge-row">
            <label>
              <input v-model="form.judgeAnswer" type="radio" value="正确" />
              <span>正确</span>
            </label>
            <label>
              <input v-model="form.judgeAnswer" type="radio" value="错误" />
              <span>错误</span>
            </label>
          </div>

          <div v-else class="answer-block">
            <textarea v-model="form.shortAnswer" rows="4" placeholder="填写简答题参考答案" />
          </div>
        </section>

        <label>
          权重
          <input v-model.number="form.weight" min="0" step="0.1" type="number" />
        </label>

        <label class="switch">
          <input v-model="form.enabled" type="checkbox" />
          <span>启用这道题（参与抽题）</span>
        </label>
      </div>

      <div class="actions">
        <button class="btn primary" type="button" @click="saveQuestion">{{ isCreateMode ? '新增题目' : '保存修改' }}</button>
        <button class="btn" type="button" @click="backToQuestionBank">返回列表</button>
      </div>

      <p class="status">{{ statusText }}</p>
    </section>
  </main>
</template>

<style scoped>
.question-detail-page {
  display: grid;
  gap: 14px;
}

.panel {
  background: #fff;
  border-radius: 14px;
  border: 1px solid #d9ecff;
  padding: 16px;
}

.form-panel {
  display: grid;
  gap: 14px;
}

.head-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.head-row h2 {
  margin: 0;
  font-size: 20px;
}

.head-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.grid-two {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.full {
  grid-column: 1 / -1;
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

.answer-panel {
  border: 1px solid #d6eaff;
  border-radius: 12px;
  padding: 12px;
  display: grid;
  gap: 10px;
  background: #fafdff;
}

.answer-panel h3 {
  margin: 0;
  font-size: 15px;
}

.answer-block {
  display: grid;
  gap: 8px;
}

.hint {
  margin: 0;
  font-size: 12px;
  color: #64748b;
}

.multi-list {
  gap: 6px;
}

.check-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.judge-row {
  display: flex;
  align-items: center;
  gap: 18px;
}

.actions {
  display: flex;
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

.status {
  min-height: 22px;
  margin: 0;
  color: #334155;
}

.loading {
  color: #64748b;
}

@media (max-width: 760px) {
  .grid-two {
    grid-template-columns: 1fr;
  }
}
</style>