import { useState, type FormEvent } from 'react'
import { resetPassword } from '../api/auth'

function passwordProblem(password: string): string {
  if (password.length < 8) return 'Пароль должен содержать не меньше 8 символов.'
  if (!/\d/.test(password)) return 'Добавьте в пароль хотя бы одну цифру.'
  return ''
}

export function ResetPasswordPage() {
  const token = new URLSearchParams(window.location.search).get('token') || ''
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy || !token) return
    const problem = passwordProblem(password)
    if (problem) {
      setError(problem)
      return
    }
    if (password !== repeat) {
      setError('Пароли не совпадают.')
      return
    }
    setBusy(true)
    setError('')
    try {
      await resetPassword(token, password)
      setDone(true)
      window.history.replaceState({}, '', '/')
    } catch (submitError) {
      setError(
        submitError instanceof Error
          ? submitError.message
          : 'Не удалось изменить пароль',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid min-h-full place-items-center bg-[#F3F0EA] p-5">
      <div className="w-full max-w-[360px] rounded-[32px] bg-white p-6 shadow-sm">
        <div className="text-xl font-extrabold tracking-tight">
          <span className="text-ink">Sobes</span>
          <span className="text-[#FF5722]">Pro</span>
        </div>

        {done ? (
          <div className="mt-6 grid gap-4">
            <h1 className="m-0 text-xl font-bold text-ink">
              Пароль изменён
            </h1>
            <p className="m-0 text-sm text-muted">
              Войдите с новым паролем. Все старые сессии завершены.
            </p>
            <a
              href="/"
              className="rounded-full bg-[#1B7F61] px-4 py-3 text-center text-sm font-bold text-white">
              Перейти ко входу
            </a>
          </div>
        ) : (
          <>
            <h1 className="m-0 mt-5 text-2xl font-extrabold text-ink">
              Новый пароль
            </h1>
            <p className="m-0 mt-1 text-sm text-muted">
              Придумайте новый пароль для входа.
            </p>
            {!token ? (
              <p className="m-0 mt-4 text-sm text-danger">
                Ссылка не содержит токен. Запросите восстановление ещё раз.
              </p>
            ) : (
              <form className="mt-5 grid gap-2.5" onSubmit={(event) => void submit(event)}>
                <input
                  type="password"
                  autoComplete="new-password"
                  placeholder="Новый пароль"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  className="w-full rounded-full border border-[#1B7F61] bg-white px-4 py-3 text-sm outline-none"
                />
                <input
                  type="password"
                  autoComplete="new-password"
                  placeholder="Повторите пароль"
                  value={repeat}
                  onChange={(event) => setRepeat(event.target.value)}
                  className="w-full rounded-full border border-[#1B7F61] bg-white px-4 py-3 text-sm outline-none"
                />
                {error ? (
                  <p className="m-0 text-xs text-danger">{error}</p>
                ) : null}
                <button
                  type="submit"
                  disabled={busy}
                  className="mt-1 w-full cursor-pointer rounded-full border-0 bg-[#1B7F61] py-3.5 font-bold text-white disabled:opacity-50">
                  {busy ? 'Сохраняю…' : 'Сохранить пароль'}
                </button>
              </form>
            )}
          </>
        )}
      </div>
    </div>
  )
}
