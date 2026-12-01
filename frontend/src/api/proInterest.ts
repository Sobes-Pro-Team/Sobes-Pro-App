import { apiRequest } from './http'

export type ProInterestSummary = {
  users: number
  clicks: number
  clicked: boolean
  my_clicks: number
}

export function getProInterestSummary(): Promise<ProInterestSummary> {
  return apiRequest('/api/v1/pro-interest/summary')
}

export function clickProInterest(
  source = 'profile_card',
): Promise<ProInterestSummary> {
  return apiRequest('/api/v1/pro-interest/click', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source }),
  })
}
