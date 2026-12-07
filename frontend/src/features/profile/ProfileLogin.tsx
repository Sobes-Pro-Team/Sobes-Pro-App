import { useState, type FormEvent } from 'react'
import { forgotPassword, telegramLoginUrl } from '../../api/auth'
import { useAuth } from '../../auth/useAuth'
import { config, publicUrl } from '../../config'
import { GoogleLoginButton } from './GoogleLoginButton'

type Mode = 'login' | 'register' | 'forgot'

type Props = {
  notice?: string
}

function passwordChecks(password: string) {
  return {
    length: password.length >= 8,
    digit: /\d/.test(password),
    upper: /[A-ZА-ЯЁ]/.test(password),
  }
}

function strengthLabel(password: string): string {
  const checks = passwordChecks(password)
  const score = Number(checks.length) + Number(checks.digit) + Number(checks.upper)
  if (!password) return ''
  if (score <= 1) return 'слабая'
  if (score === 2) return 'средняя'
  return 'надёжная'
}

export function ProfileLogin({ notice = '' }: Props) {
  const { error, loginWithEmail, registerWithEmail } = useAuth()
  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [consentChecked, setConsentChecked] = useState(false)
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState('')
  const [forgotSent, setForgotSent] = useState(false)
  const checks = passwordChecks(password)
  const strength = strengthLabel(password)
  const consent = config.app.consent
  const canSubmit =
    mode === 'forgot'
      ? email.trim().length > 0
      : email.trim().length > 0 &&
        password.length > 0 &&
        (mode === 'login' ||
          (checks.length && checks.digit && consentChecked))

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy || !canSubmit) return
    setBusy(true)
    setFormError('')
    try {
      if (mode === 'login') {
        await loginWithEmail(email.trim(), password)
      } else if (mode === 'register') {
        await registerWithEmail(
          email.trim(),
          password,
          consentChecked,
          consent.version,
        )
      } else {
        await forgotPassword(email.trim())
        setForgotSent(true)
      }
    } catch (loginError) {
      setFormError(
        loginError instanceof Error
          ? loginError.message
          : 'Не удалось выполнить действие',
      )
    } finally {
      setBusy(false)
    }
  }

  function switchMode(next: Mode) {
    setMode(next)
    setFormError('')
    setPassword('')
    setForgotSent(false)
    if (next !== 'register') setConsentChecked(false)
  }

  const message = formError || (mode === 'login' ? error : '')
  const title =
    mode === 'login'
      ? 'С возвращением!'
      : mode === 'register'
        ? 'Создай аккаунт'
        : 'Восстановление пароля'
  const subtitle =
    mode === 'login'
      ? 'Продолжим подготовку'
      : mode === 'register'
        ? 'Шаг 1 из 2'
        : 'Пришлём ссылку для сброса пароля'

  return (
    <div className="min-h-full bg-[#F3F0EA] px-4 py-6">
      <div className="mx-auto w-full max-w-[360px] rounded-[32px] bg-white p-6 shadow-sm">
        <div className="text-xl font-extrabold tracking-tight">
          <span className="text-ink">Sobes</span>
          <span className="text-[#FF5722]">Pro</span>
        </div>

        <h1 className="m-0 mt-5 text-2xl font-extrabold text-ink">{title}</h1>
        <p className="m-0 mt-1 text-sm text-muted">{subtitle}</p>

        {notice ? (
          <p className="m-0 mt-3 rounded-xl bg-[#FFF0E6] px-3 py-2 text-xs text-[#8A4B2A]">
            {notice}
          </p>
        ) : null}

        <form className="mt-5 grid gap-2.5" onSubmit={(event) => void submit(event)}>
          <input
            type="email"
            autoComplete="email"
            aria-label="Email"
            placeholder="anna@mail.ru"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="w-full rounded-full border border-[#1B7F61] bg-white px-4 py-3 text-sm text-ink outline-none placeholder:text-[#A8A39B] focus:ring-2 focus:ring-[#D5EEE3]"
          />

          {mode === 'forgot' ? null : (
            <input
              type="password"
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              aria-label="Пароль"
              placeholder="••••••"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className={`w-full rounded-full border bg-white px-4 py-3 text-sm text-ink outline-none placeholder:text-[#A8A39B] focus:ring-2 focus:ring-[#D5EEE3] ${
                message ? 'border-[#D92D20]' : 'border-[#1B7F61]'
              }`}
            />
          )}

          {mode === 'login' ? (
            <button
              type="button"
              onClick={() => switchMode('forgot')}
              className="justify-self-end cursor-pointer border-0 bg-transparent p-0 text-xs font-semibold text-[#1B7F61]"
            >
              Забыли пароль?
            </button>
          ) : null}

          {mode === 'register' ? (
            <>
              <div className="grid gap-1.5 pt-1">
                <div className="flex items-center justify-between text-xs text-muted">
                  <span>Надёжность: {strength || '—'}</span>
                </div>
                <div className="grid grid-cols-3 gap-1">
                  {[0, 1, 2].map((index) => {
                    const score =
                      Number(checks.length) +
                      Number(checks.digit) +
                      Number(checks.upper)
                    return (
                      <span
                        key={index}
                        className={`h-1.5 rounded-full ${
                          index < score ? 'bg-[#FF8A3D]' : 'bg-[#EBE7DF]'
                        }`}
                      />
                    )
                  })}
                </div>
                <div className="grid gap-1 text-xs text-muted">
                  <span className={checks.length ? 'text-[#1B7F61]' : ''}>
                    {checks.length ? '✓' : '○'} Не меньше 8 символов
                  </span>
                  <span className={checks.digit ? 'text-[#1B7F61]' : ''}>
                    {checks.digit ? '✓' : '○'} Есть цифра
                  </span>
                  <span className={checks.upper ? 'text-[#1B7F61]' : ''}>
                    {checks.upper ? '✓' : '○'} Есть заглавная буква
                  </span>
                </div>
              </div>

              <label className="flex items-start gap-2 rounded-xl bg-[#F3F0EA] p-3 text-xs text-ink">
                <input
                  type="checkbox"
                  checked={consentChecked}
                  onChange={(event) => setConsentChecked(event.target.checked)}
                  className="mt-0.5 h-4 w-4 shrink-0 accent-[#1B7F61]"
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
            </>
          ) : null}

          {forgotSent ? (
            <p className="m-0 rounded-xl bg-[#D5EEE3] px-3 py-2 text-xs text-[#1B7F61]">
              Если email зарегистрирован, письмо отправлено.
            </p>
          ) : null}

          {message ? (
            <p className="m-0 text-xs text-[#D92D20]">{message}</p>
          ) : null}

          <button
            type="submit"
            disabled={busy || !canSubmit}
            className="mt-1 w-full cursor-pointer rounded-full border-0 bg-[#1B7F61] py-3.5 font-bold text-white transition-colors hover:bg-[#166A51] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {busy
              ? 'Подождите…'
              : mode === 'login'
                ? 'Войти'
                : mode === 'register'
                  ? 'Продолжить'
                  : 'Отправить ссылку'}
          </button>
        </form>

        {mode === 'forgot' ? (
          <p className="m-0 mt-4 text-center text-xs text-muted">
            <button
              type="button"
              onClick={() => switchMode('login')}
              className="cursor-pointer border-0 bg-transparent p-0 text-xs font-semibold text-[#1B7F61]"
            >
              ← Вернуться ко входу
            </button>
          </p>
        ) : (
          <>
            <div className="my-4 flex items-center gap-2 text-xs text-muted">
              <span className="h-px flex-1 bg-[#EBE7DF]" />
              или
              <span className="h-px flex-1 bg-[#EBE7DF]" />
            </div>

            <div className="grid gap-2">
              <GoogleLoginButton />
              <button
                type="button"
                onClick={() => window.location.assign(telegramLoginUrl())}
                className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-full border border-[#1A1A1A] bg-white px-4 py-3 text-sm font-semibold text-ink"
              >
                <img
                  src={publicUrl('icons/telegram.png')}
                  alt=""
                  className="h-5 w-5 object-contain"
                />
                Войти через Telegram
              </button>
            </div>

            <p className="m-0 mt-5 text-center text-xs text-muted">
              {mode === 'login' ? 'Нет аккаунта?' : 'Уже есть аккаунт?'}{' '}
              <button
                type="button"
                onClick={() => switchMode(mode === 'login' ? 'register' : 'login')}
                className="cursor-pointer border-0 bg-transparent p-0 text-xs font-semibold text-[#1B7F61]"
              >
                {mode === 'login' ? 'Регистрация' : 'Войти'}
              </button>
            </p>
          </>
        )}
      </div>
    </div>
  )
}
