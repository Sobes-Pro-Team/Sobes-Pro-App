import type { LeagueEntry, LeagueGroup } from '../../api/ratings'
import { formatPoints } from '../tests/formatPoints'

type Props = {
  entries: LeagueEntry[]
  group: LeagueGroup
}

function visibleIndexes(entries: LeagueEntry[], group: LeagueGroup): Set<number> {
  const visible = new Set<number>()
  const promotion = group.promotion_zone
  const demotionStart = entries.length - group.demotion_zone
  for (let index = 0; index < promotion; index += 1) {
    visible.add(index)
  }
  for (let index = demotionStart; index < entries.length; index += 1) {
    visible.add(index)
  }
  const meIndex = entries.findIndex((entry) => entry.is_me)
  if (meIndex >= promotion && meIndex < demotionStart) {
    for (
      let index = Math.max(promotion, meIndex - 1);
      index <= meIndex;
      index += 1
    ) {
      visible.add(index)
    }
  }
  return visible
}

export function LeagueTable({ entries, group }: Props) {
  const visible = visibleIndexes(entries, group)
  const demotionStart = entries.length - group.demotion_zone
  const middleStart = [...visible]
    .filter(
      (index) =>
        index >= group.promotion_zone && index < demotionStart,
    )
    .sort((a, b) => a - b)[0]

  return (
    <div className="grid gap-1.5">
      {entries.map((entry, index) => {
        if (!visible.has(index)) return null
        const showPromotion = index === 0
        const showStaying = index === middleStart
        const showDemotion =
          index === demotionStart && demotionStart >= group.promotion_zone

        return (
          <div key={entry.user_id}>
            {showPromotion ? (
              <div className="mb-1 flex items-center gap-1 text-[0.7rem] font-bold tracking-wide text-[#1B7F61]">
                ▲ ЗОНА ПОВЫШЕНИЯ · топ-{group.promotion_zone}
              </div>
            ) : null}
            {showStaying ? (
              <div className="my-1 flex items-center gap-2 text-[0.7rem] font-medium text-[#5F5854]">
                <span className="h-px flex-1 bg-[#EBE7DF]" />
                остаёшься в лиге
                <span className="h-px flex-1 bg-[#EBE7DF]" />
              </div>
            ) : null}
            {showDemotion ? (
              <div className="mt-1 mb-1 flex items-center gap-1 text-[0.7rem] font-bold tracking-wide text-[#A64800]">
                ▼ ЗОНА ПОНИЖЕНИЯ · последние места
              </div>
            ) : null}

            <div
              className={`flex items-center gap-2 rounded-2xl px-2 py-1.5 sm:gap-2.5 sm:py-2 ${
                entry.is_me ? 'bg-[#D5EEE3]' : 'bg-transparent'
              }`}>
              <span className="w-5 shrink-0 text-right text-xs font-bold text-[#5F5854] sm:w-6 sm:text-sm">
                {entry.rank}
              </span>
              <span className="grid h-7 w-7 shrink-0 place-items-center overflow-hidden rounded-full bg-[#70BFA1] text-xs font-bold text-white sm:h-8 sm:w-8 sm:text-sm">
                {entry.avatar_url ? (
                  <img
                    src={entry.avatar_url}
                    alt=""
                    className="h-full w-full object-cover"
                  />
                ) : (
                  entry.initial
                )}
              </span>
              <span className="min-w-0 flex-1 truncate text-xs font-semibold text-[#1A1A1A] sm:text-sm">
                {entry.display_name}
              </span>
              <span className="shrink-0 whitespace-nowrap text-xs font-bold text-[#1A1A1A] sm:text-sm">
                {formatPoints(entry.points)}
              </span>
            </div>
          </div>
        )
      })}
    </div>
  )
}
