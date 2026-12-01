import type { PageId } from '../config'

type Props = {
  page: PageId
}

export function NavIcon({ page }: Props) {
  if (page === 'tests') {
    return (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
        <path
          d="M5 12.5l4.2 4.2L19 7"
          stroke="#6F6B65"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    )
  }

  if (page === 'resume') {
    return (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
        <path
          d="M7 3.5h7l4 4v13H7z"
          stroke="#8ECFEB"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
        <path d="M14 3.5v4h4M9.5 11h5M9.5 14h5M9.5 17h3" stroke="#8ECFEB" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    )
  }

  if (page === 'interview') {
    return (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
        <path
          d="M5 6.5h14v9H9l-4 3.5v-12.5z"
          stroke="#6F6B65"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
        <circle cx="9" cy="11" r="0.9" fill="#6F6B65" />
        <circle cx="12" cy="11" r="0.9" fill="#6F6B65" />
        <circle cx="15" cy="11" r="0.9" fill="#6F6B65" />
      </svg>
    )
  }

  if (page === 'rating') {
    return (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
        <path
          d="M7 4h10v4.5a5 5 0 0 1-10 0V4z"
          stroke="#D99A1E"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
        <path d="M7 6H4.5v1.5A3.5 3.5 0 0 0 8 11M17 6h2.5v1.5A3.5 3.5 0 0 1 16 11M12 13.5V18M8.5 20h7M9.5 18h5" stroke="#D99A1E" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    )
  }

  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
      <circle cx="12" cy="7.5" r="3.2" stroke="#3B82C4" strokeWidth="1.7" />
      <path
        d="M5.5 20c.6-3.4 2.9-5.2 6.5-5.2s5.9 1.8 6.5 5.2"
        stroke="#3B82C4"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
    </svg>
  )
}
