import { useEffect, useState } from 'react'
import { useAuth } from '../../auth/useAuth'
import { resendVerification } from '../../api/auth'
import {
  getMyRating,
  setLeagueOptOut,
  type MyRating,
} from '../../api/ratings'
import {
  getTestLanguages,
  type TestLanguage,
} from '../../api/tests'
import {
  clickProInterest,
  getProInterestSummary,
  type ProInterestSummary,
} from '../../api/proInterest'
import { formatPlace, pluralize } from '../tests/formatPoints'
import type { ProfileUser } from './types'

type Props = {
  user: ProfileUser
  isDemo?: boolean
  onOpenSettings: () => void
  onOpenAbout: () => void
  onOpenKeys: () => void
  onOpenLeague: () => void
  onOpenPro: () => void
  onGoRating: () => void
  onLogout: () => void
}

const menuItemClass =
  'flex w-full items-center gap-2 rounded-xl border-0 bg-transparent px-3 py-2.5 text-left text-sm font-medium text-ink transition-colors hover:bg-[#D5EEE3] cursor-pointer'

function pointsLabel(value: number): string {
  return `${pluralize(value, 'балл', 'балла', 'баллов')} всего`
}

function streakLabel(value: number): string {
  return `${pluralize(value, 'день', 'дня', 'дней')} серии`
}

function testsLabel(value: number): string {
  return pluralize(value, 'тест', 'теста', 'тестов')
}

export function ProfileHome({
  user,
  isDemo = false,
  onOpenSettings,
  onOpenAbout,
  onOpenKeys,
  onOpenLeague,
  onOpenPro,
  onGoRating,
  onLogout,
}: Props) {
  const [menuOpen, setMenuOpen] = useState(false)
  const [name, setName] = useState(user.name)
  const [editingName, setEditingName] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [rating, setRating] = useState<MyRating | null>(null)
  const [languages, setLanguages] = useState<TestLanguage[]>([])
  const [optOut, setOptOut] = useState(false)
  const [savingLeague, setSavingLeague] = useState(false)
  const [leagueError, setLeagueError] = useState('')
  const [proInterest, setProInterest] = useState<ProInterestSummary | null>(null)
  const [proBusy, setProBusy] = useState(false)
  const [proError, setProError] = useState('')
  const [resendBusy, setResendBusy] = useState(false)
  const [resendNotice, setResendNotice] = useState('')
  const { saveProfile, user: authUser } = useAuth()

  useEffect(() => {
    let cancelled = false
    Promise.all([
      getMyRating().catch(() => null),
      getTestLanguages().catch(() => []),
      getProInterestSummary().catch(() => null),
    ]).then(([ratingData, languageData, proData]) => {
      if (cancelled) return
      setRating(ratingData)
      setLanguages(languageData)
      setProInterest(proData)
      setOptOut(Boolean(ratingData?.opt_out))
    })
    return () => {
      cancelled = true
    }
  }, [])

  function choose(action: () => void) {
    setMenuOpen(false)
    action()
  }

  async function commitName() {
    const next = name.trim()
    setEditingName(false)
    if (!next || next === user.name) return
    try {
      await saveProfile({ display_name: next })
      setSaveError('')
    } catch (error) {
      setSaveError(
        error instanceof Error ? error.message : 'Не удалось сохранить имя',
      )
    }
  }

  async function toggleLeague() {
    if (savingLeague) return
    setSavingLeague(true)
    setLeagueError('')
    try {
      await setLeagueOptOut(!optOut)
      setOptOut((value) => !value)
    } catch (error) {
      setLeagueError(
        error instanceof Error
          ? error.message
          : 'Не удалось сохранить настройку',
      )
    } finally {
      setSavingLeague(false)
    }
  }

  async function handleProInterest() {
    if (proBusy || proInterest?.clicked) return
    setProBusy(true)
    setProError('')
    try {
      const next = await clickProInterest('profile_card')
      setProInterest(next)
    } catch (error) {
      setProError(
        error instanceof Error
          ? error.message
          : 'Не удалось сохранить интерес',
      )
    } finally {
      setProBusy(false)
    }
  }

  async function resendEmail() {
    if (resendBusy) return
    setResendBusy(true)
    setResendNotice('')
    try {
      await resendVerification()
      setResendNotice('Письмо отправлено. Проверьте почту.')
    } catch (error) {
      setResendNotice(
        error instanceof Error ? error.message : 'Не удалось отправить письмо',
      )
    } finally {
      setResendBusy(false)
    }
  }

  const leagueLabel = optOut
    ? 'вне лиг'
    : rating
      ? formatPlace(rating.league_rank)
      : '—'

  return (
    <div className="min-h-full bg-white">
      <header className="sticky top-0 z-10 flex h-[var(--spacing-topbar)] items-center justify-between gap-2.5 border-b border-line bg-white pr-3 pl-4">
        <h2 className="m-0 min-w-0 flex-none truncate text-[1.1rem] font-semibold">
          Профиль
        </h2>
        <button
          type="button"
          aria-label="Меню профиля"
          aria-expanded={menuOpen}
          className={`grid h-10 w-10 place-items-center rounded-full border-0 transition-all duration-200 ${
            menuOpen
              ? 'bg-[#D5EEE3] text-[#1B7F61] shadow-inner'
              : 'bg-[#F3F0EA] text-[#5F5854] hover:bg-[#D5EEE3] hover:text-[#1B7F61]'
          } cursor-pointer`}
          onClick={() => setMenuOpen((value) => !value)}
        >
          <svg
            viewBox="0 0 24 24"
            className="h-5 w-5"
            fill="currentColor"
            aria-hidden="true"
          >
            <circle cx="12" cy="5" r="1.8" />
            <circle cx="12" cy="12" r="1.8" />
            <circle cx="12" cy="19" r="1.8" />
          </svg>
        </button>

        {menuOpen ? (
          <div className="absolute right-3 top-full z-20 mt-2 grid w-56 gap-1 rounded-2xl border border-[#EBE7DF] bg-white p-2 shadow-[0_14px_34px_rgba(26,26,26,0.14)]">
            <button
              type="button"
              className={menuItemClass}
              onClick={() => choose(onOpenSettings)}
            >
              <span aria-hidden>⚙️</span>
              Настройки
            </button>
            <button
              type="button"
              className={menuItemClass}
              onClick={() => choose(onOpenAbout)}
            >
              <span aria-hidden>ℹ️</span>
              About
            </button>
            <button
              type="button"
              className={menuItemClass}
              onClick={() => choose(onOpenKeys)}
            >
              <span aria-hidden>🔑</span>
              Настройка ключей
            </button>
            <div className="my-1 h-px bg-[#EBE7DF]" />
            {isDemo ? (
              <div className="px-3 py-2 text-xs text-muted">
                Демо-режим · без выхода
              </div>
            ) : (
              <button
                type="button"
                className={`${menuItemClass} text-[#D92D20] hover:bg-[#FDECEA]`}
                onClick={() => choose(onLogout)}
              >
                <span aria-hidden>↪</span>
                Выйти
              </button>
            )}
          </div>
        ) : null}
      </header>

      <div className="mx-auto w-full max-w-xl px-4 pt-4 pb-6">
        {authUser?.has_password && !authUser.email_verified ? (
          <section className="mb-4 grid gap-2 rounded-2xl border border-[#F0C9A8] bg-[#FFF0E6] p-3.5">
            <p className="m-0 text-sm font-semibold text-[#8A4B2A]">
              Подтвердите email
            </p>
            <p className="m-0 text-xs leading-relaxed text-[#8A4B2A]">
              Мы отправили письмо на {authUser.email}. Подтвердите адрес, чтобы
              защитить аккаунт и получать важные уведомления.
            </p>
            <button
              type="button"
              disabled={resendBusy}
              onClick={() => void resendEmail()}
              className="w-full cursor-pointer rounded-full border border-[#8A4B2A] bg-white py-2.5 text-xs font-semibold text-[#8A4B2A] disabled:opacity-50"
            >
              {resendBusy ? 'Отправляю…' : 'Отправить письмо повторно'}
            </button>
            {resendNotice ? (
              <p className="m-0 text-xs text-[#8A4B2A]">{resendNotice}</p>
            ) : null}
          </section>
        ) : null}

        <section className="flex items-center gap-3">
          <div className="grid h-14 w-14 shrink-0 place-items-center overflow-hidden rounded-full bg-[#1B7F61] text-xl font-bold text-white">
            {user.avatarUrl ? (
              <img
                src={user.avatarUrl}
                alt={user.name}
                className="h-full w-full object-cover"
                draggable={false}
              />
            ) : (
              user.name.slice(0, 1).toUpperCase()
            )}
          </div>
          <div className="min-w-0">
            {editingName ? (
              <input
                autoFocus
                aria-label="Имя пользователя"
                className="w-full rounded-lg border border-[#9ED8C2] bg-white px-2 py-1 font-sans text-base font-semibold text-ink outline-none"
                value={name}
                onChange={(event) => setName(event.target.value)}
                onBlur={() => void commitName()}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') event.currentTarget.blur()
                  if (event.key === 'Escape') {
                    setName(user.name)
                    setEditingName(false)
                  }
                }}
              />
            ) : (
              <button
                type="button"
                onClick={() => setEditingName(true)}
                className="m-0 max-w-full cursor-pointer truncate border-0 bg-transparent p-0 text-left text-lg font-bold text-ink"
                title="Изменить имя"
              >
                {user.name}
              </button>
            )}
            <div className="text-xs text-muted">
              {[user.direction, user.grade].filter(Boolean).join(' · ') ||
                'Sobes Pro'}
            </div>
            {saveError ? (
              <p className="m-0 mt-1 text-xs text-danger">{saveError}</p>
            ) : null}
          </div>
        </section>

        <section className="mt-4 grid gap-2">
          <div className="flex items-center gap-2.5 rounded-2xl bg-[#F3F0EA] px-3 py-2.5">
            <span aria-hidden className="text-base">
              🏆
            </span>
            <span className="min-w-0 flex-1 text-sm font-semibold text-ink">
              Участвовать в рейтинге
            </span>
            <button
              type="button"
              role="switch"
              aria-checked={!optOut}
              disabled={savingLeague}
              onClick={() => void toggleLeague()}
              className={`relative h-6 w-10 shrink-0 cursor-pointer rounded-full border-0 transition-colors disabled:opacity-50 ${
                optOut ? 'bg-[#EBE7DF]' : 'bg-[#1B7F61]'
              }`}
            >
              <span
                className={`absolute top-1 h-4 w-4 rounded-full bg-white shadow transition-all ${
                  optOut ? 'left-1' : 'left-5'
                }`}
              />
            </button>
            <button
              type="button"
              onClick={onOpenLeague}
              className="shrink-0 cursor-pointer border-0 bg-transparent p-0 text-xs font-semibold text-[#1B7F61]"
            >
              Ещё
            </button>
          </div>
          {leagueError ? (
            <p className="m-0 text-xs text-danger">{leagueError}</p>
          ) : null}

          <button
            type="button"
            onClick={onGoRating}
            className="flex items-center justify-between gap-2 rounded-2xl border border-[#9ED8C2] bg-[#D5EEE3] px-3 py-2.5 text-left"
          >
            <span className="flex min-w-0 items-center gap-2 text-sm font-semibold text-ink">
              <span aria-hidden>🏅</span>
              <span className="truncate">
                {rating?.league.title ?? 'Бронзовая лига'}
              </span>
            </span>
            <span className="shrink-0 text-sm font-bold text-[#1B7F61]">
              {leagueLabel}
            </span>
          </button>
        </section>

        <section className="mt-3 grid grid-cols-3 gap-2">
          <div className="rounded-2xl bg-[#F3F0EA] px-2 py-2.5 text-center">
            <div className="text-lg font-bold text-ink">
              {rating?.total_points ?? 0}
            </div>
            <div className="text-[0.6rem] leading-tight text-muted">
              {pointsLabel(rating?.total_points ?? 0)}
            </div>
          </div>
          <div className="rounded-2xl bg-[#F3F0EA] px-2 py-2.5 text-center">
            <div className="text-lg font-bold text-ink">
              {rating?.streak_days ?? 0}
            </div>
            <div className="text-[0.6rem] leading-tight text-muted">
              {streakLabel(rating?.streak_days ?? 0)}
            </div>
          </div>
          <div className="rounded-2xl bg-[#F3F0EA] px-2 py-2.5 text-center">
            <div className="text-lg font-bold text-ink">
              {rating?.tests_completed ?? 0}
            </div>
            <div className="text-[0.6rem] leading-tight text-muted">
              {testsLabel(rating?.tests_completed ?? 0)}
            </div>
          </div>
        </section>

        <section className="mt-3 rounded-2xl bg-[#F3F0EA] p-3.5">
          <h3 className="m-0 text-sm font-bold text-ink">
            Прогресс по языкам
          </h3>
          <div className="mt-2 grid max-h-[240px] gap-2 overflow-y-auto pr-1">
            {languages.map((language) => {
              const percent =
                language.best_total > 0
                  ? Math.round(
                      (language.best_correct / language.best_total) * 100,
                    )
                  : 0
              return (
                <div key={language.slug} className="grid gap-1">
                  <div className="flex items-center justify-between text-xs text-muted">
                    <span>{language.title}</span>
                    <span>{percent}%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-[#EBE7DF]">
                    <div
                      className="h-full rounded-full bg-[#70BFA1] transition-all"
                      style={{ width: `${percent}%` }}
                    />
                  </div>
                </div>
              )
            })}
          </div>
        </section>

        <div className="mt-3 grid gap-2.5 rounded-2xl bg-[#FFF0E6] p-3.5 text-left">
          <div>
            <div className="text-sm font-bold text-[#8A4B2A]">
              Бесплатный план
            </div>
            <p className="m-0 mt-1 text-xs leading-relaxed text-[#8A4B2A]">
              Сейчас всё бесплатно
            </p>
          </div>
          <button
            type="button"
            disabled={proBusy || Boolean(proInterest?.clicked)}
            onClick={() => void handleProInterest()}
            className={`w-full cursor-pointer rounded-full border-0 py-3 text-sm font-bold transition-colors disabled:cursor-default ${
              proInterest?.clicked
                ? 'bg-[#D5EEE3] text-[#1B7F61]'
                : 'bg-[#1B7F61] text-white hover:bg-[#166A51]'
            }`}
          >
            {proInterest?.clicked
              ? 'Вы в списке ✓'
              : proBusy
                ? 'Сохраняю…'
                : 'Хочу Pro'}
          </button>
          <button
            type="button"
            onClick={onOpenPro}
            className="justify-self-start cursor-pointer border-0 bg-transparent p-0 text-xs font-semibold text-[#1B7F61]"
          >
            Узнать про Pro →
          </button>
          {proError ? (
            <p className="m-0 text-xs text-danger">{proError}</p>
          ) : null}
        </div>

        {isDemo ? (
          <p className="m-0 mt-4 text-center text-[0.65rem] text-muted">
            Демо-режим · данные общие для всех посетителей
          </p>
        ) : null}
      </div>
    </div>
  )
}
