<script setup lang="ts">
import { computed, ref } from 'vue'

import type { Question } from '../types/models'

const props = defineProps<{
  question: Question
}>()

const emit = defineEmits<{
  answered: []
}>()

const showAnswer = ref(false)

const answerText = computed(() => {
  const answer = props.question.answer
  return Array.isArray(answer) ? answer.join(' / ') : answer
})

const questionTypeLabel = computed(() => {
  const typeMap: Record<string, string> = {
    single: '单选题',
    multiple: '多选题',
    judge: '判断题',
    short: '简答题',
  }
  return typeMap[props.question.type] || props.question.type
})
</script>

<template>
  <section class="question-card">
    <header>
      <span class="qid">第 {{ question.id }} 题</span>
      <span class="qtype">{{ questionTypeLabel }}</span>
    </header>

    <h2>{{ question.stem }}</h2>

    <ol class="options" v-if="question.options.length">
      <li v-for="(item, idx) in question.options" :key="`${question.id}-${idx}`">
        <strong>{{ String.fromCharCode(65 + idx) }}.</strong>
        <span>{{ item }}</span>
      </li>
    </ol>

    <div class="actions">
      <button class="secondary" type="button" @click="showAnswer = !showAnswer">
        {{ showAnswer ? '隐藏答案' : '显示答案' }}
      </button>
      <button class="primary" type="button" @click="emit('answered')">答题完成</button>
    </div>

    <p v-if="showAnswer" class="answer-bar">答案：{{ answerText }}</p>
  </section>
</template>

<style scoped>
.question-card {
  width: clamp(720px, 72vw, 860px);
  min-height: 420px;
  border-radius: 24px;
  border: 1px solid #d9ebff;
  background: #ffffff;
  color: #0f172a;
  padding: 28px;
  box-shadow: 0 26px 58px rgba(15, 23, 42, 0.24);
  display: flex;
  flex-direction: column;
}

header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
  font-size: 16px;
  font-weight: 700;
  color: #334155;
}

.qid {
  letter-spacing: 0.4px;
}

.qtype {
  color: #1e293b;
}

h2 {
  margin: 0 0 18px;
  font-size: clamp(28px, 2.5vw, 32px);
  font-weight: 700;
  line-height: 1.4;
}

.options {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 10px;
}

.options li {
  min-height: 52px;
  border-radius: 12px;
  border: 1px solid #d7e8ff;
  background: #f8fbff;
  padding: 12px 14px;
  display: flex;
  align-items: center;
  gap: 8px;
  color: #0f172a;
}

.options strong {
  color: #2563eb;
}

.actions {
  margin-top: auto;
  padding-top: 18px;
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

button {
  border: none;
  border-radius: 12px;
  height: 44px;
  padding: 0 18px;
  font-size: 15px;
  font-weight: 700;
  cursor: pointer;
}

button.primary {
  background: #5abeff;
  color: #fff;
}

button.secondary {
  background: #eff7ff;
  color: #0f172a;
  border: 1px solid #cfe9ff;
}

.answer-bar {
  margin: 14px 0 0;
  border-radius: 12px;
  border: 1px solid #9be6b4;
  background: #e8fdf0;
  color: #166534;
  font-weight: 700;
  padding: 12px 14px;
}

@media (max-width: 920px) {
  .question-card {
    width: min(100%, 860px);
    min-height: 360px;
    padding: 20px;
  }

  header {
    font-size: 14px;
  }

  h2 {
    font-size: 24px;
  }

  .actions {
    flex-wrap: wrap;
  }

  button {
    flex: 1;
    min-width: 120px;
  }
}
</style>
