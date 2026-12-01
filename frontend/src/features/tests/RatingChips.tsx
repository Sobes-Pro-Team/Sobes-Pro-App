import type { MyRating } from '../../api/ratings'
import { formatDays, formatPlace, formatPoints } from './formatPoints'

type Props = {
  rating: MyRating | null
}

const chipClass =
  'inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1.5 text-xs font-semibold sm:text-sm'

export function RatingChips({ rating }: Props) {
  const streak = rating?.streak_days ?? 0
  const points = rating?.total_points ?? 0
  const league = rating?.league.short ?? 'Бронза'
  const rank = rating?.league_rank ?? 1
  const rankLabel = rating?.opt_out ? 'вне лиг' : formatPlace(rank)

  return (
    <div className="flex flex-nowrap items-center gap-1.5 overflow-x-auto pb-0.5">
      <span className={`${chipClass} bg-[#FFF0E6] text-[#8A4B2A]`}>
        <span aria-hidden>🔥</span>
        {formatDays(streak)}
      </span>
      <span className={`${chipClass} bg-[#EFEDE7] text-ink`}>
        <span aria-hidden>⭐</span>
        {formatPoints(points)}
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
