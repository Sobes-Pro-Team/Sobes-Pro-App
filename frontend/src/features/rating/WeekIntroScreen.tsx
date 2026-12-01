import type { WeekIntro } from '../../api/ratings'
import { formatDays, formatPoints } from '../tests/formatPoints'
import { LeagueMedal } from './LeagueMedal'

type Props = {
  intro: WeekIntro
  onDone: () => void
  onShare: () => void
}

const prepositional: Record<string, string> = {
  bronze: 'Бронзовой лиге',
  silver: 'Серебряной лиге',
  gold: 'Золотой лиге',
  emerald: 'Изумрудной лиге',
  diamond: 'Алмазной лиге',
}

const accusative: Record<string, string> = {
  bronze: 'Бронзовую',
  silver: 'Серебряную',
  gold: 'Золотую',
  emerald: 'Изумрудную',
  diamond: 'Алмазную',
}

export function WeekIntroScreen({ intro, onDone, onShare }: Props) {
  const promoted = intro.type === 'promoted'
  const target = intro.from_league
    ? (accusative[intro.from_league.code] ?? intro.from_league.title)
    : 'лигу выше'

  return (
    <div className="min-h-full bg-white">
      <div className="mx-auto grid w-full max-w-xl gap-5 p-3 sm:p-4">
        <div className="grid gap-5 rounded-3xl bg-white p-5 text-center shadow-md sm:p-6">
          <div className="grid justify-items-center gap-2 pt-2">
            <div className="grid h-28 w-28 place-items-center rounded-[32px] bg-[#F3F0EA] sm:h-32 sm:w-32">
              <LeagueMedal code={intro.league.code} size={80} />
            </div>
            <h2 className="m-0 mt-2 text-xl font-extrabold text-[#1A1A1A] sm:text-2xl">
              {promoted
                ? `Ты в ${prepositional[intro.league.code] ?? intro.league.title}!`
                : `Новая неделя — ${intro.league.title}`}
            </h2>
            <p className="m-0 max-w-[320px] text-sm leading-relaxed text-[#5F5854]">
              {promoted
                ? `Вошёл в топ-5 с результатом ${formatPoints(intro.points)}. Новая неделя — новые соперники`
                : `Начнём с чистого листа. Ты уже набрал ${formatPoints(intro.points)} — это хорошая база`}
            </p>
          </div>

        {promoted ? (
          <div className="grid gap-1.5 rounded-2xl border border-[#9ED8C2] bg-[#D5EEE3] px-4 py-3 text-left">
            <div className="flex items-center justify-between text-sm font-semibold text-[#1A1A1A]">
              <span>Серия</span>
              <span>🔥 {formatDays(intro.streak_days)}</span>
            </div>
            <div className="flex items-center justify-between text-sm font-semibold text-[#1A1A1A]">
              <span>Баллов за неделю</span>
              <span>{intro.points}</span>
            </div>
          </div>
        ) : (
          <div className="grid gap-1.5 rounded-2xl bg-[#FFF0E6] px-4 py-3 text-left text-[#8A4B2A]">
            <span className="text-sm font-bold">
              Как вернуться в {target}?
            </span>
            <span className="text-xs leading-relaxed">
              Один тест в день и одно интервью в неделю дают около 250 баллов
            </span>
          </div>
        )}

        <div className="grid gap-3 pt-2">
          <button
            type="button"
            onClick={onDone}
            className="w-full cursor-pointer rounded-2xl border-0 bg-[#1B7F61] py-4 font-bold text-white shadow-md transition-colors hover:bg-[#166A51]">
            {promoted ? 'Дальше' : 'Начать неделю'}
          </button>
          {promoted ? (
            <button
              type="button"
              onClick={onShare}
              className="cursor-pointer border-0 bg-transparent text-sm font-semibold text-[#1B7F61]">
              Поделиться
            </button>
          ) : null}
        </div>
        </div>
      </div>
    </div>
  )
}
