type Props = {
  onBack: () => void
}

export function ProPlaceholder({ onBack }: Props) {
  return (
    <div className="min-h-full bg-white">
      <div className="mx-auto w-full max-w-xl px-4 pt-3">
        <button
          type="button"
          onClick={onBack}
          className="cursor-pointer border-0 bg-transparent p-0 text-sm font-medium text-muted"
        >
          ← Назад
        </button>
      </div>

      <div className="mx-auto flex w-full max-w-xl flex-col items-center px-6 pt-16 text-center">
        <svg
          viewBox="0 0 64 64"
          className="h-16 w-16"
          fill="#1A1A1A"
          aria-hidden="true"
        >
          <path d="M32 3l4.5 20.2L56 12l-10.8 17.5L64 32l-18.8 2.5L56 52l-19.5-11.2L32 61l-4.5-20.2L8 52l10.8-17.5L0 32l18.8-2.5L8 12l19.5 11.2z" />
        </svg>

        <h1 className="m-0 mt-8 text-2xl font-extrabold text-ink">
          Pro ещё в разработке
        </h1>
        <p className="m-0 mt-3 max-w-[320px] text-sm leading-relaxed text-muted">
          Спасибо за интерес! Ничего не списано. Мы сообщим, когда он станет
          доступен
        </p>
      </div>
    </div>
  )
}
