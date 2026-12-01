import type { TestPointsBreakdown } from '../../api/tests'
import { formatMultiplier, formatPoints } from './formatPoints'

type Props = {
  pointsEarned: number
  breakdown: TestPointsBreakdown
}

export function ResultPointsCard({ pointsEarned, breakdown }: Props) {
  const terms: string[] = []
  if (breakdown.completion > 0) {
    terms.push(`${breakdown.completion} за тест`)
  }
  if (breakdown.correct > 0) {
    terms.push(`${breakdown.correct} за верные`)
  }
  if (breakdown.first_of_day > 0) {
    terms.push(`${breakdown.first_of_day} первый тест дня`)
  }

  const modifiers: string[] = []
  if (breakdown.difficulty !== 1) {
    modifiers.push(`сложность ${formatMultiplier(breakdown.difficulty)}`)
  }
  if (breakdown.repeat !== 1) {
    modifiers.push(`повтор ${formatMultiplier(breakdown.repeat)}`)
  }
  if (breakdown.daily_cap !== 1) {
    modifiers.push(`потолок ${formatMultiplier(breakdown.daily_cap)}`)
  }

  return (
    <div className="grid gap-1.5 rounded-2xl border border-[#9ED8C2] bg-[#EAF6F1] px-4 py-3.5 text-left">
      <div className="flex items-start justify-between gap-3">
        <span className="text-base font-bold text-[#1B7F61]">
          +{formatPoints(pointsEarned)}
        </span>
        {breakdown.multiplier > 1 ? (
          <span className="whitespace-nowrap text-xs font-medium text-[#4D7C6C]">
            {formatMultiplier(breakdown.multiplier)} серия
          </span>
        ) : null}
      </div>
      <p className="m-0 text-xs leading-relaxed text-[#4D7C6C]">
        {terms.length ? terms.join(' + ') : 'Начислений пока нет'}
      </p>
      {modifiers.length ? (
        <p className="m-0 text-xs text-[#4D7C6C]">
          {modifiers.join(' · ')}
        </p>
      ) : null}
    </div>
  )
}
