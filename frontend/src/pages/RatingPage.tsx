import { useEffect, useState } from 'react'
import {
  getLeagueOverview,
  markIntroSeen,
  setLeagueOptOut,
  type LeagueOverview,
} from '../api/ratings'
import { LeagueScreen } from '../features/rating/LeagueScreen'
import { WeekIntroScreen } from '../features/rating/WeekIntroScreen'

type Props = {
  onGoTests: () => void
}

export function RatingPage({ onGoTests }: Props) {
  const [overview, setOverview] = useState<LeagueOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  async function reload() {
    setLoading(true)
    try {
      const data = await getLeagueOverview()
      setOverview(data)
      setError('')
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : 'Не удалось загрузить рейтинг',
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let cancelled = false
    getLeagueOverview()
      .then((data) => {
        if (cancelled) return
        setOverview(data)
        setError('')
      })
      .catch((loadError: unknown) => {
        if (cancelled) return
        setError(
          loadError instanceof Error
            ? loadError.message
            : 'Не удалось загрузить рейтинг',
        )
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function handleIntroDone() {
    await markIntroSeen().catch(() => undefined)
    setOverview((current) => (current ? { ...current, intro: null } : current))
  }

  async function handleShare() {
    if (!overview?.intro) return
    const text = `Я в ${overview.intro.league.title}! Баллов за неделю: ${overview.intro.points}`
    try {
      if (navigator.share) {
        await navigator.share({ title: 'Рейтинг', text })
      } else {
        await navigator.clipboard.writeText(text)
      }
    } catch {
      // sharing is optional
    }
  }

  async function handleRejoin() {
    await setLeagueOptOut(false).catch(() => undefined)
    await reload()
  }

  if (loading) {
    return (
      <div className="grid min-h-full place-items-center bg-white text-sm text-muted">
        Загрузка рейтинга…
      </div>
    )
  }

  if (error) {
    return (
      <div className="mx-auto grid min-h-full w-full max-w-xl gap-3 bg-white p-4">
        <p className="m-0 text-sm text-danger">{error}</p>
        <button
          type="button"
          onClick={() => void reload()}
          className="cursor-pointer rounded-xl border border-line bg-white px-4 py-2 text-sm font-semibold">
          Повторить
        </button>
      </div>
    )
  }

  if (!overview) return null

  if (overview.intro) {
    return (
      <WeekIntroScreen
        intro={overview.intro}
        onDone={() => void handleIntroDone()}
        onShare={() => void handleShare()}
      />
    )
  }

  if (overview.opt_out) {
    return (
      <div className="min-h-full bg-white">
        <div className="mx-auto grid w-full max-w-xl gap-4 p-4">
          <div className="grid gap-3 rounded-3xl bg-white p-6 text-center shadow-md">
            <h2 className="m-0 text-xl font-bold text-[#1A1A1A]">
              Ты вне лиг
            </h2>
            <p className="m-0 text-sm text-[#5F5854]">
              Баллы продолжают копиться, но новые недели не назначаются.
            </p>
            <button
              type="button"
              onClick={() => void handleRejoin()}
              className="mt-2 w-full cursor-pointer rounded-2xl border-0 bg-[#1B7F61] py-4 font-bold text-white">
              Вернуться в лиги
            </button>
          </div>
        </div>
      </div>
    )
  }

  return <LeagueScreen overview={overview} onGoTests={onGoTests} />
}
