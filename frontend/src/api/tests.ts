import { apiRequest } from './http'

export type TestLanguage = {
  slug: string
  title: string
  icon: string
  tests_count: number
  best_correct: number
  best_total: number
  attempts_count: number
}

export type TestStats = {
  completed_count: number
}

export type TestQuestion = {
  id: string
  question: string
  options: string[]
}

export type TestAttempt = {
  attempt_id: string
  language: string
  language_title: string
  total: number
  questions: TestQuestion[]
}

export type TestAnswer = {
  question_id: string
  selected_index: number
  correct_index: number
  correct_option: string
  is_correct: boolean
  points: number
  attempt_points: number
  correct_streak: number
  answered_count: number
  correct_count: number
  finished: boolean
}

export type TestWrongQuestion = {
  question: string
  options: string[]
  selected_index: number
  correct_index: number
  correct_option: string
}

export type TestPointsBreakdown = {
  correct: number
  completion: number
  first_of_day: number
  difficulty: number
  repeat: number
  daily_cap: number
  multiplier: number
}

export type TestResult = {
  attempt_id: string
  language: string
  language_title: string
  correct_count: number
  total: number
  points_earned: number
  points_breakdown: TestPointsBreakdown
  total_points: number
  weekly_points: number
  streak_days: number
  league: { code: string; title: string; short: string }
  league_rank: number
  rank_delta: number | null
  wrong_questions: TestWrongQuestion[]
}

export function getTestLanguages(): Promise<TestLanguage[]> {
  return apiRequest('/api/v1/tests/languages')
}

export function getTestStats(): Promise<TestStats> {
  return apiRequest('/api/v1/tests/stats')
}

export function startTest(language: string): Promise<TestAttempt> {
  return apiRequest('/api/v1/tests/attempts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ language }),
  })
}

export function answerTest(
  attemptId: string,
  questionId: string,
  selectedIndex: number,
): Promise<TestAnswer> {
  return apiRequest(`/api/v1/tests/attempts/${attemptId}/answers`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question_id: questionId,
      selected_index: selectedIndex,
    }),
  })
}

export function finishTest(attemptId: string): Promise<TestResult> {
  return apiRequest(`/api/v1/tests/attempts/${attemptId}/finish`, {
    method: 'POST',
  })
}
