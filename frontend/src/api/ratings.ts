import { apiRequest } from './http'

export type League = {
  code: string
  title: string
  short: string
}

export type MyRating = {
  total_points: number
  weekly_points: number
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
  week_end: string
  opt_out: boolean
}

export type LeagueWeek = {
  start: string
  end: string
}

export type LeagueGroup = {
  size: number
  promotion_zone: number
  demotion_zone: number
  promotion_threshold: number
}

export type LeagueEntry = {
  rank: number
  user_id: string
  display_name: string
  initial: string
  avatar_url: string | null
  points: number
  is_me: boolean
}

export type LeagueMe = {
  rank: number
  points: number
  gap_to_promotion: number
  in_promotion: boolean
  in_demotion: boolean
}

export type WeekIntro = {
  type: 'promoted' | 'demoted'
  league: League
  from_league: League | null
  points: number
  rank: number
  streak_days: number
}

export type LeagueOverview = {
  week: LeagueWeek
  league: League
  group: LeagueGroup
  me: LeagueMe | null
  entries: LeagueEntry[]
  intro: WeekIntro | null
  opt_out: boolean
}

export function getMyRating(): Promise<MyRating> {
  return apiRequest('/api/v1/tests/rating/me')
}

export function getLeagueOverview(): Promise<LeagueOverview> {
  return apiRequest('/api/v1/rating/league')
}

export function markIntroSeen(): Promise<void> {
  return apiRequest('/api/v1/rating/intro-seen', { method: 'POST' })
}

export function setLeagueOptOut(optOut: boolean): Promise<void> {
  return apiRequest('/api/v1/rating/opt-out', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ opt_out: optOut }),
  })
}
