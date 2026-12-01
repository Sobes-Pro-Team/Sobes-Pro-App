import type { LeagueOverview } from '../../api/ratings'
import { formatPlace, formatPoints } from '../tests/formatPoints'
import { LeagueMedal } from './LeagueMedal'
import { LeagueTable } from './LeagueTable'
import { WeekTimer } from './WeekTimer'

type Props = {
  overview: LeagueOverview
  onGoTests: () => void
}

export function LeagueScreen({ overview, onGoTests }: Props) {
  const me = overview.me
  const hint = me
    ? me.in_promotion
      ? `Ты в зоне повышения · топ-${overview.group.promotion_zone}`
      : me.in_demotion
        ? 'Ты в зоне понижения'
        : `До зоны повышения ${formatPoints(me.gap_to_promotion)}`
    : ''

  return (
    <div className="min-h-full bg-white">
      <div className="mx-auto grid w-full max-w-xl gap-4 p-3 sm:p-4">
        <div className="grid gap-4 rounded-3xl bg-white p-4 shadow-md sm:p-5">
          <div className="grid justify-items-center gap-1">
            <LeagueMedal code={overview.league.code} size={64} />
            <h2 className="m-0 mt-1 text-xl font-extrabold text-[#1A1A1A] sm:text-2xl">
              {overview.league.title}
            </h2>
            <WeekTimer end={overview.week.end} />
          </div>

          {me ? (
            <div className="rounded-2xl border border-[#9ED8C2] bg-[#D5EEE3] px-3 py-2.5 sm:px-4 sm:py-3">
              <div className="text-sm font-bold text-[#1A1A1A] sm:text-base">
                Ты на {formatPlace(me.rank)}
              </div>
              <div className="mt-0.5 text-xs text-[#4D7C6C] sm:text-sm">
                {hint}
              </div>
              <div className="mt-1 text-[0.7rem] text-[#4D7C6C]">
                Баллов за неделю: {formatPoints(me.points)}
              </div>
            </div>
          ) : null}

          <div className="pr-1">
            <LeagueTable entries={overview.entries} group={overview.group} />
          </div>

          <button
            type="button"
            onClick={onGoTests}
            className="w-full cursor-pointer rounded-2xl border-0 bg-[#1B7F61] py-4 font-bold text-white shadow-md transition-colors hover:bg-[#166A51]">
            Набрать баллы
          </button>
        </div>
      </div>
    </div>
  )
}
