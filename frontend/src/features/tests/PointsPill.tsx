import { formatPoints } from './formatPoints'

type Props = {
  points: number
}

export function PointsPill({ points }: Props) {
  return (
    <span className="inline-flex items-center whitespace-nowrap rounded-full bg-[#FFF0E6] px-3 py-1.5 text-sm font-semibold text-[#B45309]">
      +{formatPoints(points)}
    </span>
  )
}
