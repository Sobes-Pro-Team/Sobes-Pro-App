import { config, publicUrl } from '../../config'

type Props = {
  onBack: () => void
}

export function AboutPage({ onBack }: Props) {
  const consent = config.app.consent

  return (
    <div className="min-h-full bg-white">
      <header className="sticky top-0 z-10 flex h-[var(--spacing-topbar)] items-center gap-3 border-b border-line bg-white px-4">
        <button
          type="button"
          onClick={onBack}
          className="cursor-pointer border-0 bg-transparent p-0 text-sm font-medium text-muted">
          ← Назад
        </button>
        <h2 className="m-0 text-[1.1rem] font-semibold">About</h2>
      </header>

      <div className="mx-auto grid w-full max-w-xl gap-4 px-4 py-4 text-sm text-ink">
        <section className="grid gap-2 rounded-2xl bg-[#F3F0EA] p-4">
          <h3 className="m-0 text-base font-bold">Sobes Pro</h3>
          <p className="m-0 leading-relaxed text-muted">
            Сервис подготовки к техническим собеседованиям: тренировочные
            интервью, разбор резюме, тесты по языкам программирования и
            рейтинг. Проект находится в закрытой бете.
          </p>
        </section>

        <section className="grid gap-2 rounded-2xl bg-[#F3F0EA] p-4">
          <h3 className="m-0 text-base font-bold">Поддержка</h3>
          <p className="m-0 text-muted">
            Вопросы и проблемы:{' '}
            <a
              href={`mailto:${consent.supportEmail}`}
              className="font-semibold text-[#1B7F61] underline">
              {consent.supportEmail}
            </a>
          </p>
          <p className="m-0 text-xs text-muted">
            Мы отвечаем в рабочие дни и обрабатываем обращения по мере
            поступления.
          </p>
        </section>

        <section className="grid gap-2 rounded-2xl bg-[#F3F0EA] p-4">
          <h3 className="m-0 text-base font-bold">Документы</h3>
          <a
            href={publicUrl(consent.privacyUrl)}
            target="_blank"
            rel="noreferrer"
            className="text-[#1B7F61] underline">
            Политика конфиденциальности
          </a>
          <a
            href={publicUrl(consent.termsUrl)}
            target="_blank"
            rel="noreferrer"
            className="text-[#1B7F61] underline">
            Условия использования
          </a>
          <p className="m-0 text-xs text-muted">
            Версия согласия: {consent.version}
          </p>
        </section>
      </div>
    </div>
  )
}
