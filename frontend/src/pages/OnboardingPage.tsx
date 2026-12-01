import { useState, type FormEvent } from 'react'
import { useAuth } from '../auth/useAuth'

const DIRECTIONS = ['Development', 'QA', 'BA/SA']
const GRADES = ['Стажёр', 'Junior', 'Middle', 'Senior']

export function OnboardingPage() {
  const { user, completeOnboarding, logout } = useAuth()
  const profile = user?.profile ?? {}
  const [nickname, setNickname] = useState(user?.display_name ?? '')
  const [direction, setDirection] = useState(
    typeof profile.direction === 'string' ? profile.direction : 'Development',
  )
  const [grade, setGrade] = useState(
    typeof profile.grade === 'string' ? profile.grade : 'Junior',
  )
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (!user) return null

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await completeOnboarding({
        nickname: nickname.trim(),
        direction: direction.trim(),
        grade,
      })
    } catch (submitError) {
      setError(
        submitError instanceof Error
          ? submitError.message
          : 'Не удалось сохранить профиль',
      )
    } finally {
      setBusy(false)
    }
  }

  const canSubmit = nickname.trim().length >= 2 && direction.trim().length >= 2

  return (
    <div className="min-h-full bg-white">
      <div className="mx-auto flex min-h-[100dvh] w-full max-w-xl flex-col px-5 py-5">
        <div className="flex items-center justify-between">
          <div className="text-lg font-extrabold tracking-tight">
            <span className="text-ink">Sobes</span>
            <span className="text-[#FF5722]">Pro</span>
          </div>
          <button
            type="button"
            onClick={() => void logout()}
            className="cursor-pointer border-0 bg-transparent p-0 text-xs font-medium text-muted"
          >
            Выйти
          </button>
        </div>

        <div className="mt-8">
          <h1 className="m-0 text-2xl font-extrabold text-ink">
            Расскажи о себе
          </h1>
          <p className="m-0 mt-1 text-xs text-muted">
            Шаг 2 из 2 · изменить можно в профиле
          </p>
          <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-[#EBE7DF]">
            <div className="h-full w-full rounded-full bg-[#70BFA1]" />
          </div>
        </div>

        <form className="mt-6 grid gap-5" onSubmit={(event) => void submit(event)}>
          <div className="grid gap-2">
            <label className="text-sm font-bold text-ink" htmlFor="nickname">
              Ник для рейтинга
            </label>
            <input
              id="nickname"
              value={nickname}
              maxLength={40}
              onChange={(event) => setNickname(event.target.value)}
              className="w-full rounded-full border border-[#1B7F61] bg-white px-4 py-3 text-sm text-ink outline-none focus:ring-2 focus:ring-[#D5EEE3]"
            />
            <p className="m-0 text-xs text-muted">В таблице виден только ник</p>
          </div>

          <div className="grid gap-2">
            <span className="text-sm font-bold text-ink">Направление</span>
            <div className="flex flex-wrap gap-2">
              {DIRECTIONS.map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setDirection(item)}
                  className={`cursor-pointer rounded-full border px-3 py-1.5 text-xs font-medium ${
                    direction === item
                      ? 'border-[#1B7F61] bg-[#D5EEE3] text-[#1B7F61]'
                      : 'border-[#EBE7DF] bg-[#F3F0EA] text-muted'
                  }`}
                >
                  {item}
                </button>
              ))}
            </div>
            <input
              aria-label="Своё направление"
              placeholder="Или своё направление"
              value={direction}
              maxLength={64}
              onChange={(event) => setDirection(event.target.value)}
              className="mt-1 w-full rounded-full border border-[#EBE7DF] bg-white px-4 py-2.5 text-sm text-ink outline-none focus:border-[#1B7F61]"
            />
          </div>

          <div className="grid gap-2">
            <span className="text-sm font-bold text-ink">Грейд</span>
            <div className="flex flex-wrap gap-2">
              {GRADES.map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setGrade(item)}
                  className={`cursor-pointer rounded-full border px-3 py-1.5 text-xs font-medium ${
                    grade === item
                      ? 'border-[#1B7F61] bg-[#D5EEE3] text-[#1B7F61]'
                      : 'border-[#EBE7DF] bg-[#F3F0EA] text-muted'
                  }`}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          {error ? <p className="m-0 text-sm text-[#D92D20]">{error}</p> : null}

          <button
            type="submit"
            disabled={busy || !canSubmit}
            className="mt-2 w-full cursor-pointer rounded-full border-0 bg-[#1B7F61] py-4 font-bold text-white shadow-md transition-colors hover:bg-[#166A51] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {busy ? 'Сохраняю…' : 'Начать'}
          </button>
        </form>
      </div>
    </div>
  )
}
