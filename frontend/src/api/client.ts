import axios from 'axios'
import type {
  DrawConfig,
  DrawNextResponse,
  DrawSnapshot,
  ImportResult,
  Question,
  QuestionListResponse,
} from '../types/models'

const API_PORT = 39123
const API_PREFIX = '/api'

function resolveApiBaseURL() {
  const envBaseURL = import.meta.env.VITE_API_BASE_URL?.trim()
  if (envBaseURL) {
    return envBaseURL.replace(/\/+$/, '')
  }

  if (!import.meta.env.DEV) {
    return API_PREFIX
  }

  if (typeof window === 'undefined') {
    return `http://127.0.0.1:${API_PORT}${API_PREFIX}`
  }

  const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:'
  return `${protocol}//${window.location.hostname}:${API_PORT}${API_PREFIX}`
}

const api = axios.create({
  baseURL: resolveApiBaseURL(),
  timeout: 10000,
})

export const apiClient = {
  async getQuestions() {
    const { data } = await api.get<QuestionListResponse>('/questions')
    return data.items
  },

  async upsertQuestion(payload: Question) {
    const { data } = await api.post<Question>('/questions', payload)
    return data
  },

  async deleteQuestion(id: string) {
    await api.delete(`/questions/${id}`)
  },

  async importQuestions(payload: { questions: Question[]; merge: boolean }) {
    const { data } = await api.post<ImportResult>('/questions/import', payload)
    return data
  },

  async importQuestionsFile(file: File) {
    const form = new FormData()
    form.append('file', file)
    const { data } = await api.post<ImportResult>('/questions/import-file', form)
    return data
  },

  async getConfig() {
    const { data } = await api.get<DrawConfig>('/config')
    return data
  },

  async saveConfig(payload: DrawConfig) {
    const { data } = await api.put<DrawConfig>('/config', payload)
    return data
  },

  async drawStart() {
    const { data } = await api.post('/draw/start')
    return data
  },

  async drawNext() {
    const { data } = await api.post<DrawNextResponse>('/draw/next')
    return data
  },

  async drawFinish(questionId: string) {
    const { data } = await api.post(`/draw/finish/${questionId}`)
    return data
  },

  async getDrawState() {
    const { data } = await api.get<DrawSnapshot>('/draw/state')
    return data
  },
}