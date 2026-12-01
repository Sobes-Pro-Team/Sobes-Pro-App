type Props = {
  code: string
  size?: number
}

const palettes: Record<
  string,
  { coin: string; coinLight: string; edge: string }
> = {
  bronze: { coin: "#C47A3A", coinLight: "#E8A96A", edge: "#8A4B2A" },
  silver: { coin: "#9AA6B2", coinLight: "#D5DCE4", edge: "#5F6B78" },
  gold: { coin: "#E0A526", coinLight: "#F7D36B", edge: "#9A6500" },
  emerald: { coin: "#1B9A78", coinLight: "#6FD3B5", edge: "#0F5D49" },
  diamond: { coin: "#2F9BD6", coinLight: "#8ED4F5", edge: "#16628C" },
}

export function LeagueMedal({ code, size = 56 }: Props) {
  const palette = palettes[code] ?? palettes.bronze

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role="img"
      aria-label="Медаль лиги">
      <path d="M18 3h10l4 19-9 6-9-6z" fill="#3B82F6" />
      <path d="M46 3H36l-4 19 9 6 9-6z" fill="#2563EB" />
      <circle
        cx="32"
        cy="38"
        r="19"
        fill={palette.coinLight}
        stroke={palette.edge}
        strokeWidth="2"
      />
      <circle
        cx="32"
        cy="38"
        r="14"
        fill={palette.coin}
        stroke={palette.edge}
        strokeWidth="1.5"
      />
      <path
        d="M32 28.5l2.9 5.9 6.5.9-4.7 4.6 1.1 6.4-5.8-3-5.8 3 1.1-6.4-4.7-4.6 6.5-.9z"
        fill="#FFFFFF"
        opacity="0.9"
      />
    </svg>
  )
}
