import { createContext } from 'react'
import type { AuthUser, OnboardingPayload, ProfileUpdate } from '../api/auth'

export type AuthStatus = 'loading' | 'authenticated' | 'anonymous'

export type AuthContextValue = {
  user: AuthUser | null
  status: AuthStatus
  error: string
  loginWithGoogle: (credential: string) => Promise<void>
  loginWithEmail: (email: string, password: string) => Promise<void>
  registerWithEmail: (
    email: string,
    password: string,
    acceptConsent: boolean,
    consentVersion: string,
  ) => Promise<void>
  completeOnboarding: (payload: OnboardingPayload) => Promise<void>
  acceptConsent: (version: string) => Promise<void>
  logout: () => Promise<void>
  saveProfile: (payload: ProfileUpdate) => Promise<void>
  refresh: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)
