export type Question = {
  id: string
  type: string
  stem: string
  options: string[]
  answer: string | string[]
  enabled: boolean
  weight: number
}

export type ThemeConfig = {
  backgroundType: 'color' | 'gradient' | 'image'
  backgroundValue: string
  logoUrl: string
  logoEnabled: boolean
  logoSize: number
}

export type DrawAnimationMode = 'marquee' | 'random' | 'direct' | 'marquee_ease' | 'zone_elimination' | 'flash_snap'
export type DrawStopMode = 'auto' | 'manual'

export type DrawConfig = {
  selectedQuestionIds: string[]
  optionShuffle: boolean
  animationMode: DrawAnimationMode
  stopMode: DrawStopMode
  titleText: string
  drawButtonText: string
  gridRows: number
  gridColumns: number
  theme: ThemeConfig
}

export type DrawState = {
  drawnQuestionIds: string[]
  lastDrawnId: string | null
  finished: boolean
}

export type DrawSnapshot = {
  config: DrawConfig
  state: DrawState
  totalCount: number
  availableCount: number
}

export type DrawNextResponse = {
  question: Question | null
  remainingCount: number
  finished: boolean
}

export type QuestionListResponse = {
  items: Question[]
}

export type ImportResult = {
  inserted: number
  total: number
}