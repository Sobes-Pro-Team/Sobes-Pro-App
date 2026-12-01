import { useEffect, useState } from 'react'
import { getMyRating, setLeagueOptOut } from '../../api/ratings'

type Props = {
  onBack: () => void
}

export function LeagueSettings({ onBack }: Props) {
  const [optOut, setOptOut] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    getMyRating()
      .then((rating) => {
        if (!cancelled) setOptOut(rating.opt_out)
      })
      .catch((loadError: unknown) => {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : 'Не удалось загрузить настройки лиг',
          )
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function toggle() {
    if (saving) return
    setSaving(true)
    setError('')
    try {
      await setLeagueOptOut(!optOut)
      setOptOut((value) => !value)
    } catch (saveError) {
      setError(
        saveError instanceof Error
          ? saveError.message
          : 'Не удалось сохранить настройку',
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="w-full">
      <header className="sticky top-0 z-10 flex h-[var(--spacing-topbar)] items-center gap-3 border-b border-line bg-bg-elevated px-4">
        <button
          type="button"
          onClick={onBack}
          className="cursor-pointer border-0 bg-transparent p-0 text-sm font-medium text-muted">
          ← Назад
        </button>
        <h2 className="m-0 text-[1.1rem] font-semibold">Лиги</h2>
      </header>

      <div className="mx-auto grid w-full max-w-xl gap-4 p-5">
        <div className="grid gap-3 rounded-3xl bg-white p-5 shadow-sm">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="text-base font-bold text-ink">
                Участвовать в лигах
              </div>
              <p className="m-0 mt-1 text-sm text-muted">
                Недельные группы до 20 человек. Если выключить, новые недели
                не будут назначаться.
              </p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={!optOut}
              disabled={loading || saving}
              onClick={() => void toggle()}
              className={`relative h-7 w-12 shrink-0 cursor-pointer rounded-full border-0 transition-colors disabled:opacity-50 ${
                optOut ? 'bg-[#EBE7DF]' : 'bg-[#1B7F61]'
              }`}>
              <span
                className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition-all ${
                  optOut ? 'left-1' : 'left-6'
                }`}
              />
            </button>
          </div>
          {error ? <p className="m-0 text-sm text-danger">{error}</p> : null}
        </div>
      </div>
    </div>
  )
}
