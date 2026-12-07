import { apiBaseUrl } from '../config'

export type AuthIdentity = {
  provider: string
  username: string | null
  display_name: string | null
  avatar_url: string | null
  email: string | null
}

export type AuthUser = {
  id: string
  display_name: string
  avatar_url: string | null
  profile: Record<string, unknown>
  identities: AuthIdentity[]
  email: string | null
  email_verified: boolean
  has_password: boolean
  consent_version: string | null
  consent_required_version: string
  consent_accepted: boolean
}

export type ProfileUpdate = {
  display_name?: string
  avatar_url?: string
  profile?: Record<string, unknown>
}

export type OnboardingPayload = {
  nickname: string
  direction: string
  grade: string
}

async function readError(response: Response): Promise<string> {
  const text = await response.text().catch(() => '')
  try {
    const payload = JSON.parse(text) as {
      detail?: { message?: string } | string
    }
    if (typeof payload.detail === 'string') return payload.detail
    if (payload.detail?.message) return payload.detail.message
  } catch {
    // keep raw text
  }
  return text.trim().slice(0, 500) || `Ошибка API (${response.status})`
}

export function googleClientId(): string {
  return import.meta.env.VITE_GOOGLE_CLIENT_ID || ''
}

export function telegramLoginUrl(): string {
  return `${apiBaseUrl}/api/v1/auth/telegram/start`
}

export async function getMe(): Promise<AuthUser | null> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/me`, {
    credentials: 'include',
  })
  if (response.status === 401) return null
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AuthUser
}

export async function loginWithGoogle(credential: string): Promise<AuthUser> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/google`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ credential }),
  })
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AuthUser
}

export async function registerWithEmail(
  email: string,
  password: string,
  acceptConsent: boolean,
  consentVersion: string,
): Promise<AuthUser> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/register`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      email,
      password,
      accept_consent: acceptConsent,
      consent_version: consentVersion,
    }),
  })
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AuthUser
}

export async function loginWithEmail(
  email: string,
  password: string,
): Promise<AuthUser> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/login`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AuthUser
}

export async function completeOnboarding(
  payload: OnboardingPayload,
): Promise<AuthUser> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/onboarding`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AuthUser
}

export async function logout(): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/logout`, {
    method: 'POST',
    credentials: 'include',
  })
  if (!response.ok && response.status !== 401) {
    throw new Error(await readError(response))
  }
}

export async function updateProfile(
  payload: ProfileUpdate,
): Promise<AuthUser> {
  const response = await fetch(`${apiBaseUrl}/api/v1/profile`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AuthUser
}

export async function forgotPassword(email: string): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/password/forgot`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email }),
  })
  if (!response.ok) throw new Error(await readError(response))
}

export async function resetPassword(
  token: string,
  newPassword: string,
): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/password/reset`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token, new_password: newPassword }),
  })
  if (!response.ok) throw new Error(await readError(response))
}

export async function changePassword(
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/password/change`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  })
  if (!response.ok) throw new Error(await readError(response))
}

export async function resendVerification(): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/email/resend`, {
    method: 'POST',
    credentials: 'include',
  })
  if (!response.ok) throw new Error(await readError(response))
}

export async function revokeAllSessions(): Promise<void> {
  const response = await fetch(
    `${apiBaseUrl}/api/v1/auth/sessions/revoke-all`,
    { method: 'POST', credentials: 'include' },
  )
  if (!response.ok) throw new Error(await readError(response))
}

export async function deleteAccount(
  confirm: string,
  password?: string,
): Promise<void> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/account`, {
    method: 'DELETE',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirm, password: password || undefined }),
  })
  if (!response.ok) throw new Error(await readError(response))
}

export async function acceptConsent(
  version: string,
  accepted: boolean,
): Promise<AuthUser> {
  const response = await fetch(`${apiBaseUrl}/api/v1/auth/consent`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ version, accepted }),
  })
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AuthUser
}
