import type { League } from '../../api/ratings'
import { formatPlace } from './formatPoints'

type Props = {
  league: League
  rank: number
  delta: number | null
}

export function LeagueBadge({ league, rank, delta }: Props) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-2xl bg-[#F3F0EA] px-4 py-3">
      <span className="flex min-w-0 items-center gap-2 text-sm font-semibold text-ink">
        <span aria-hidden>🏅</span>
        <span className="truncate">{league.title}</span>
      </span>
      <span className="flex shrink-0 items-center gap-1.5 text-sm font-bold text-[#1B7F61]">
        {rank > 0 ? formatPlace(rank) : 'вне лиг'}
        {rank > 0 && delta !== null && delta !== 0 ? (
          <span
            className={
              delta > 0 ? 'text-[#1B7F61]' : 'text-[#C2410C]'
            }>
            {delta > 0 ? `↑${delta}` : `↓${Math.abs(delta)}`}
          </span>
        ) : null}
      </span>
    </div>
  )
}
