import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { config, publicUrl } from '../config'

export function ConsentPage() {
  const { user, acceptConsent } = useAuth()
  const [checked, setChecked] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const consent = config.app.consent

  async function submit() {
    if (!checked || busy) return
    setBusy(true)
    setError('')
    try {
      await acceptConsent(consent.version)
    } catch (submitError) {
      setError(
        submitError instanceof Error
          ? submitError.message
          : 'Не удалось сохранить согласие',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-full bg-white">
      <div className="mx-auto flex min-h-[100dvh] w-full max-w-xl flex-col px-5 py-8">
        <div className="text-lg font-extrabold tracking-tight">
          <span className="text-ink">Sobes</span>
          <span className="text-[#FF5722]">Pro</span>
        </div>

        <h1 className="m-0 mt-10 text-2xl font-extrabold text-ink">
          Обработка персональных данных
        </h1>
        <p className="m-0 mt-3 text-sm leading-relaxed text-muted">
          Для работы сервиса мы обрабатываем email, профиль и историю
          подготовки. Текст резюме и сообщений может передаваться
          AI-провайдерам для генерации ответа.
        </p>

        <label className="mt-6 flex items-start gap-3 rounded-2xl bg-[#F3F0EA] p-4 text-sm text-ink">
          <input
            type="checkbox"
            checked={checked}
            onChange={(event) => setChecked(event.target.checked)}
            className="mt-0.5 h-4 w-4 accent-[#1B7F61]"
          />
          <span>
            Я согласен с{' '}
            <a
              href={publicUrl(consent.privacyUrl)}
              target="_blank"
              rel="noreferrer"
              className="font-semibold text-[#1B7F61] underline">
              политикой конфиденциальности
            </a>{' '}
            и{' '}
            <a
              href={publicUrl(consent.termsUrl)}
              target="_blank"
              rel="noreferrer"
              className="font-semibold text-[#1B7F61] underline">
              условиями использования
            </a>
            , а также обработкой персональных данных.
          </span>
        </label>

        {error ? <p className="m-0 mt-3 text-sm text-danger">{error}</p> : null}

        <button
          type="button"
          onClick={() => void submit()}
          disabled={!checked || busy}
          className="mt-6 w-full cursor-pointer rounded-full border-0 bg-[#1B7F61] py-4 font-bold text-white transition-colors hover:bg-[#166A51] disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy ? 'Сохраняю…' : 'Продолжить'}
        </button>

        {user ? (
          <p className="m-0 mt-4 text-center text-xs text-muted">
            Версия согласия: {consent.version}
          </p>
        ) : null}
      </div>
    </div>
  )
}
