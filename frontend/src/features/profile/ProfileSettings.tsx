import { useState } from 'react'
import { resendVerification } from '../../api/auth'
import { useAuth } from '../../auth/useAuth'
import { config, publicUrl } from '../../config'
import { DIRECTIONS, GRADES } from './options'
import { SecuritySettings } from './SecuritySettings'

type Props = {
  onBack: () => void
}

export function ProfileSettings({ onBack }: Props) {
  const { user, saveProfile } = useAuth()
  const [direction, setDirection] = useState(
    typeof user?.profile.direction === 'string'
      ? user.profile.direction
      : 'Development',
  )
  const [grade, setGrade] = useState(
    typeof user?.profile.grade === 'string' ? user.profile.grade : 'Junior',
  )
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  if (!user) return null
  const consent = config.app.consent

  async function save() {
    setSaving(true)
    setError('')
    setMessage('')
    try {
      await saveProfile({ profile: { direction, grade } })
      setMessage('Сохранено')
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : 'Ошибка')
    } finally {
      setSaving(false)
    }
  }

  async function resend() {
    setError('')
    setMessage('')
    try {
      await resendVerification()
      setMessage('Письмо отправлено.')
    } catch (resendError) {
      setError(resendError instanceof Error ? resendError.message : 'Ошибка')
    }
  }

  return (
    <div className="min-h-full bg-white">
      <header className="sticky top-0 z-10 flex h-[var(--spacing-topbar)] items-center gap-3 border-b border-line bg-white px-4">
        <button
          type="button"
          onClick={onBack}
          className="cursor-pointer border-0 bg-transparent p-0 text-sm font-medium text-muted">
          ← Назад
        </button>
        <h2 className="m-0 text-[1.1rem] font-semibold">Настройки</h2>
      </header>

      <div className="mx-auto grid w-full max-w-xl gap-4 px-4 py-4">
        {message ? (
          <p className="m-0 rounded-xl bg-[#D5EEE3] px-3 py-2 text-sm text-[#1B7F61]">
            {message}
          </p>
        ) : null}
        {error ? <p className="m-0 text-sm text-danger">{error}</p> : null}

        <section className="grid gap-3 rounded-2xl bg-[#F3F0EA] p-4">
          <h3 className="m-0 text-sm font-bold text-ink">Профиль</h3>
          <span className="text-xs font-medium text-muted">Направление</span>
          <div className="flex flex-wrap gap-2">
            {DIRECTIONS.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setDirection(item)}
                className={`cursor-pointer rounded-full border px-3 py-1.5 text-xs font-medium ${
                  direction === item
                    ? 'border-[#1B7F61] bg-[#D5EEE3] text-[#1B7F61]'
                    : 'border-[#EBE7DF] bg-white text-muted'
                }`}>
                {item}
              </button>
            ))}
          </div>
          <input
            value={direction}
            maxLength={64}
            onChange={(event) => setDirection(event.target.value)}
            placeholder="Своё направление"
            className="rounded-full border border-[#EBE7DF] bg-white px-4 py-2.5 text-sm outline-none focus:border-[#1B7F61]"
          />
          <span className="text-xs font-medium text-muted">Грейд</span>
          <div className="flex flex-wrap gap-2">
            {GRADES.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setGrade(item)}
                className={`cursor-pointer rounded-full border px-3 py-1.5 text-xs font-medium ${
                  grade === item
                    ? 'border-[#1B7F61] bg-[#D5EEE3] text-[#1B7F61]'
                    : 'border-[#EBE7DF] bg-white text-muted'
                }`}>
                {item}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => void save()}
            disabled={saving}
            className="mt-1 w-full rounded-full bg-[#1B7F61] py-3 text-sm font-bold text-white disabled:opacity-50">
            {saving ? 'Сохраняю…' : 'Сохранить'}
          </button>
        </section>

        <section className="grid gap-2 rounded-2xl bg-[#F3F0EA] p-4">
          <h3 className="m-0 text-sm font-bold text-ink">Email</h3>
          <p className="m-0 text-sm text-ink">
            {user.email || 'Email не указан'} ·{' '}
            {user.email_verified ? (
              <span className="font-semibold text-[#1B7F61]">подтверждён</span>
            ) : (
              <span className="font-semibold text-[#A64800]">не подтверждён</span>
            )}
          </p>
          {user.has_password && !user.email_verified ? (
            <button
              type="button"
              onClick={() => void resend()}
              className="w-full rounded-full border border-[#1B7F61] bg-white py-2.5 text-sm font-semibold text-[#1B7F61]">
              Отправить письмо повторно
            </button>
          ) : null}
        </section>

        <SecuritySettings />

        <section className="grid gap-2 rounded-2xl bg-[#F3F0EA] p-4 text-sm">
          <h3 className="m-0 text-sm font-bold text-ink">Документы</h3>
          <a
            href={publicUrl(consent.privacyUrl)}
            target="_blank"
            rel="noreferrer"
            className="text-[#1B7F61] underline">
            Политика конфиденциальности
          </a>
          <a
            href={publicUrl(consent.termsUrl)}
            target="_blank"
            rel="noreferrer"
            className="text-[#1B7F61] underline">
            Условия использования
          </a>
        </section>
      </div>
    </div>
  )
}
