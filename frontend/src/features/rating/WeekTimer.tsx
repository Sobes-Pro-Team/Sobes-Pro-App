import { useEffect, useState } from 'react'

type Props = {
  end: string
}

function remainingLabel(end: string): string {
  const diff = new Date(end).getTime() - Date.now()
  if (diff <= 0) return 'Неделя завершилась'
  const days = Math.floor(diff / 86_400_000)
  const hours = Math.floor((diff % 86_400_000) / 3_600_000)
  if (days > 0) return `До конца недели ${days} д ${hours} ч`
  if (hours > 0) return `До конца недели ${hours} ч`
  return 'До конца недели меньше часа'
}

export function WeekTimer({ end }: Props) {
  const [label, setLabel] = useState(() => remainingLabel(end))

  useEffect(() => {
    const timer = window.setInterval(() => {
      setLabel(remainingLabel(end))
    }, 60_000)
    return () => window.clearInterval(timer)
  }, [end])

  return (
    <span className="text-[0.68rem] font-medium text-[#5F5854] sm:text-xs">
      {label}
    </span>
  )
}
