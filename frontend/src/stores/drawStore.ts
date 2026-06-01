import { defineStore } from 'pinia'

import { apiClient } from '../api/client'
import type { DrawConfig, DrawState, Question } from '../types/models'

export type DrawPhase =
  | 'GRID_IDLE'
  | 'DRAWING_ANIMATION'
  | 'REVEAL_WAIT'
  | 'QUESTION_OPEN'
  | 'ALL_DONE'

const defaultConfig = (): DrawConfig => ({
  selectedQuestionIds: [],
  optionShuffle: true,
  animationMode: 'marquee',
  stopMode: 'auto',
  titleText: '知识竞赛抽题系统',
  drawButtonText: '开始抽题',
  gridRows: 4,
  gridColumns: 6,
  theme: {
    backgroundType: 'color',
    backgroundValue: '#ffffff',
    logoUrl: '',
    logoEnabled: true,
    logoSize: 56,
  },
})

const defaultState = (): DrawState => ({
  drawnQuestionIds: [],
  lastDrawnId: null,
  finished: false,
})

export const useDrawStore = defineStore('draw-store', {
  state: () => ({
    questions: [] as Question[],
    config: defaultConfig(),
    drawState: defaultState(),
    totalCount: 0,
    availableCount: 0,
    phase: 'GRID_IDLE' as DrawPhase,
    currentQuestion: null as Question | null,
    animationTargetId: null as string | null,
    loading: false,
    finishedAfterCurrent: false,
    errorMessage: '',
    pendingDrawnId: null as string | null,
  }),

  getters: {
    drawnIdSet(state) {
      return new Set(state.drawState.drawnQuestionIds)
    },

    isAllDone(state) {
      return state.phase === 'ALL_DONE'
    },
  },

  actions: {
    async bootstrap() {
      await Promise.all([this.loadQuestions(), this.refreshSnapshot()])
    },

    async loadQuestions() {
      this.questions = await apiClient.getQuestions()
      this.totalCount = this.questions.length
    },

    async refreshSnapshot() {
      const snapshot = await apiClient.getDrawState()
      this.config = snapshot.config
      this.drawState = snapshot.state
      this.totalCount = snapshot.totalCount
      this.availableCount = snapshot.availableCount
      this.pendingDrawnId = null
      if (snapshot.state.finished && this.phase === 'GRID_IDLE') {
        this.phase = 'ALL_DONE'
      }
    },

    async saveConfig(payload: DrawConfig) {
      this.config = await apiClient.saveConfig(payload)
      await this.refreshSnapshot()
    },

    async upsertQuestion(payload: Question) {
      await apiClient.upsertQuestion(payload)
      await Promise.all([this.loadQuestions(), this.refreshSnapshot()])
    },

    async deleteQuestion(id: string) {
      await apiClient.deleteQuestion(id)
      await Promise.all([this.loadQuestions(), this.refreshSnapshot()])
    },

    async importQuestionFile(file: File) {
      await apiClient.importQuestionsFile(file)
      await Promise.all([this.loadQuestions(), this.refreshSnapshot()])
    },

    async importQuestionJson(questions: Question[], merge = true) {
      await apiClient.importQuestions({ questions, merge })
      await Promise.all([this.loadQuestions(), this.refreshSnapshot()])
    },

    async startSession() {
      await apiClient.drawStart()
      this.phase = 'GRID_IDLE'
      this.currentQuestion = null
      this.animationTargetId = null
      this.pendingDrawnId = null
      this.finishedAfterCurrent = false
      this.errorMessage = ''
      await this.refreshSnapshot()
    },

    async startDraw() {
      if (this.loading || this.phase === 'DRAWING_ANIMATION') {
        return
      }
      this.errorMessage = ''
      this.pendingDrawnId = null

      if (!this.questions.length) {
        await this.loadQuestions()
      }

      if (!this.questions.length) {
        this.errorMessage = '题库尚未加载完成，请稍后重试。'
        return
      }

      try {
        this.loading = true
        const result = await apiClient.drawNext()

        if (!result.question) {
          this.phase = 'ALL_DONE'
          this.currentQuestion = null
          this.animationTargetId = null
          this.pendingDrawnId = null
          this.finishedAfterCurrent = true
          await this.refreshSnapshot()
          return
        }

        this.currentQuestion = result.question
        this.animationTargetId = result.question.id
        this.pendingDrawnId = result.question.id
        this.finishedAfterCurrent = result.finished

        this.drawState.finished = result.finished

        this.availableCount = result.remainingCount
        this.phase = 'DRAWING_ANIMATION'
      } catch (error) {
        this.pendingDrawnId = null
        this.errorMessage = '抽题失败，请检查后端服务是否启动。'
      } finally {
        this.loading = false
      }
    },

    markAnimationDone() {
      if (this.phase === 'DRAWING_ANIMATION') {
        const confirmedId = this.pendingDrawnId ?? this.animationTargetId
        if (confirmedId && !this.drawState.drawnQuestionIds.includes(confirmedId)) {
          this.drawState.drawnQuestionIds.push(confirmedId)
        }
        this.drawState.lastDrawnId = confirmedId ?? this.drawState.lastDrawnId
        this.pendingDrawnId = null
        this.phase = 'REVEAL_WAIT'
      }
    },

    revealQuestion() {
      if (this.phase === 'REVEAL_WAIT') {
        this.phase = 'QUESTION_OPEN'
      }
    },

    async finishCurrentQuestion() {
      if (!this.currentQuestion) {
        return
      }

      const questionId = this.currentQuestion.id
      await apiClient.drawFinish(questionId)
      await this.refreshSnapshot()
      this.currentQuestion = null
      this.animationTargetId = null
      this.pendingDrawnId = null
      this.phase = this.finishedAfterCurrent || this.availableCount === 0 ? 'ALL_DONE' : 'GRID_IDLE'
    },

    clearAllDoneToGrid() {
      if (this.phase === 'ALL_DONE') {
        this.phase = 'GRID_IDLE'
      }
    },
  },
})