import { apiRequest } from './http'

export type League = {
  code: string
  title: string
  short: string
}

export type MyRating = {
  total_points: number
  tests_completed: number
  correct_answers: number
  best_accuracy: number
  streak_days: number
  streak_multiplier: number
  league: League
  league_rank: number
  rank_delta: number | null
  tests_today: number
  daily_goal: number
}

export function getMyRating(): Promise<MyRating> {
  return apiRequest('/api/v1/tests/rating/me')
}
