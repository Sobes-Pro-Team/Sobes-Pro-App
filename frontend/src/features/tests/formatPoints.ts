export function pluralize(
  count: number,
  one: string,
  few: string,
  many: string,
): string {
  const abs = Math.abs(count) % 100
  const last = abs % 10
  if (abs > 10 && abs < 20) return many
  if (last === 1) return one
  if (last >= 2 && last <= 4) return few
  return many
}

export function formatPoints(count: number): string {
  return `${count} ${pluralize(count, 'балл', 'балла', 'баллов')}`
}

export function formatDays(count: number): string {
  return `${count} ${pluralize(count, 'день', 'дня', 'дней')}`
}

export function formatPlace(count: number): string {
  return `${count} место`
}

export function formatMultiplier(multiplier: number): string {
  return `×${multiplier.toFixed(1).replace('.', ',')}`
}
