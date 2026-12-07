export type PageId = 'tests' | 'resume' | 'interview' | 'rating' | 'profile'

export const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').replace(
  /\/$/,
  '',
)

export const appConfig = {
  pages: [
    { id: 'tests' as const, title: 'Тесты' },
    { id: 'resume' as const, title: 'Резюме' },
    { id: 'interview' as const, title: 'Интервью' },
    { id: 'rating' as const, title: 'Рейтинг' },
    { id: 'profile' as const, title: 'Профиль' },
  ],
  defaultPage: 'interview' as PageId,
  consent: {
    version: '2026-12',
    privacyUrl: '/privacy.html',
    termsUrl: '/terms.html',
    supportEmail: 'support@sobes.pro',
  },
  interview: {
    chats: {
      storageKey: 'mvp.interview.chats',
      maxChats: 50,
    },
  },
}

/** Путь к файлу из public/ с учётом Vite base. */
export function publicUrl(path: string) {
  const base = import.meta.env.BASE_URL || '/'
  return `${base}${path.replace(/^\//, '')}`
}
