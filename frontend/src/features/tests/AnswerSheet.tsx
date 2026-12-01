import { formatPoints } from './formatPoints'

type Props = {
  isCorrect: boolean
  points: number
  correctStreak: number
  correctOption: string
  isLastQuestion: boolean
  busy: boolean
  onNext: () => void
}

export function AnswerSheet({
  isCorrect,
  points,
  correctStreak,
  correctOption,
  isLastQuestion,
  busy,
  onNext,
}: Props) {
  const nextLabel = busy
    ? 'Завершаю…'
    : isLastQuestion
      ? 'Посмотреть результат'
      : 'Дальше'

  return (
    <div
      className={`-mx-6 -mb-6 mt-6 grid gap-4 rounded-b-3xl px-6 pt-5 pb-6 ${
        isCorrect ? 'bg-[#D5EEE3]' : 'bg-[#FFF0E6]'
      }`}>
      <div>
        <h4
          className={`m-0 text-lg font-bold ${
            isCorrect ? 'text-[#145C46]' : 'text-[#8A4B2A]'
          }`}>
          {isCorrect ? `Верно! +${formatPoints(points)} 🎉` : 'Почти!'}
        </h4>
        <p
          className={`m-0 mt-1 text-sm ${
            isCorrect ? 'text-[#2C6B56]' : 'text-[#8A4B2A]'
          }`}>
          {isCorrect
            ? `Серия верных ответов: ${correctStreak}`
            : `Правильный ответ: ${correctOption}. Ошибку разберём в конце теста`}
        </p>
      </div>

      <button
        type="button"
        onClick={onNext}
        disabled={busy}
        className="w-full cursor-pointer rounded-2xl border-0 bg-[#1B7F61] py-3.5 font-bold text-white shadow-sm transition-colors hover:bg-[#166A51] disabled:cursor-not-allowed disabled:opacity-60">
        {nextLabel}
      </button>
    </div>
  )
}
