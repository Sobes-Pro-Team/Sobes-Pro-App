import { apiBaseUrl } from '../config'

export async function readError(response: Response): Promise<string> {
  const text = await response.text().catch(() => '')
  try {
    const payload = JSON.parse(text) as { detail?: unknown }
    const detail = payload.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const first = detail[0] as { msg?: string } | undefined
      if (first?.msg) return first.msg
    }
    if (detail && typeof detail === 'object') {
      const value = detail as { message?: string }
      if (value.message) return value.message
    }
  } catch {
    // keep raw text
  }
  return text.trim().slice(0, 500) || `Ошибка API (${response.status})`
}

export async function apiRequest<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    ...init,
    credentials: 'include',
  })
  if (!response.ok) throw new Error(await readError(response))
  if (response.status === 204) return undefined as T
  const text = await response.text()
  return (text ? JSON.parse(text) : undefined) as T
}
