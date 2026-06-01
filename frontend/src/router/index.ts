import { createRouter, createWebHashHistory } from 'vue-router'

import DrawConfigPage from '../pages/DrawConfigPage.vue'
import DrawPage from '../pages/DrawPage.vue'
import QuestionBankPage from '../pages/QuestionBankPage.vue'
import QuestionDetailPage from '../pages/QuestionDetailPage.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', redirect: '/draw' },
    { path: '/draw', name: 'draw', component: DrawPage },
    { path: '/question-bank', name: 'question-bank', component: QuestionBankPage },
    { path: '/question-bank/new', name: 'question-create', component: QuestionDetailPage },
    { path: '/question-bank/:id', name: 'question-detail', component: QuestionDetailPage },
    { path: '/draw-config', name: 'draw-config', component: DrawConfigPage },
  ],
})
