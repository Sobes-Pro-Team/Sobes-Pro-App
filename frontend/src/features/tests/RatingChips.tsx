import type { MyRating } from '../../api/ratings'
import { formatDays, formatPlace, formatPoints } from './formatPoints'

type Props = {
  rating: MyRating | null
}

const chipClass =
  'inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-2 py-1.5 text-[0.68rem] font-semibold sm:px-2.5 sm:text-sm'

export function RatingChips({ rating }: Props) {
  const streak = rating?.streak_days ?? 0
  const points = rating?.total_points ?? 0
  const league = rating?.league.short ?? 'Бронза'
  const rank = rating?.league_rank ?? 1
  const rankLabel = rating?.opt_out ? 'вне лиг' : formatPlace(rank)

  return (
    <div className="flex flex-wrap items-center gap-1.5 pb-0.5 min-[360px]:flex-nowrap min-[360px]:overflow-x-auto">
      <span className={`${chipClass} bg-[#FFF0E6] text-[#8A4B2A]`}>
        <span aria-hidden>🔥</span>
        {formatDays(streak)}
      </span>
      <span className={`${chipClass} bg-[#EFEDE7] text-ink`}>
        <span aria-hidden>⭐</span>
        {formatPoints(points)}
        <span className="hidden text-[0.55rem] font-medium text-muted min-[360px]:inline">
          всего
        </span>
      </span>
      <span
        className={`${chipClass} border border-[#9ED8C2] bg-[#E3EFEB] text-[#1B7F61]`}>
        {league} · {rankLabel}
        <span aria-hidden className="text-base leading-none">
          ›
        </span>
      </span>
    </div>
  )
}
