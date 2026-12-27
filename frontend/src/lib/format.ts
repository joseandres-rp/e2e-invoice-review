const LOCALE = 'en-GB'

export function formatMoney(amount: string, currency: string | null): string {
  // Intl throws on anything that is not a three-letter currency code.
  if (currency === null || !/^[A-Z]{3}$/.test(currency)) return amount
  return new Intl.NumberFormat(LOCALE, { style: 'currency', currency }).format(Number(amount))
}

export function formatDate(isoDate: string): string {
  // The API sends a date without a time. UTC keeps the day the same everywhere.
  return new Intl.DateTimeFormat(LOCALE, { dateStyle: 'long', timeZone: 'UTC' }).format(
    new Date(isoDate),
  )
}

/** A moment in the reader's own time zone. */
export function formatDateTime(isoDateTime: string): string {
  return new Intl.DateTimeFormat(LOCALE, { dateStyle: 'medium', timeStyle: 'short' }).format(
    new Date(isoDateTime),
  )
}

export function formatFileSize(bytes: number): string {
  const megabytes = bytes / (1024 * 1024)
  return megabytes >= 1 ? `${megabytes.toFixed(1)} MB` : `${Math.ceil(bytes / 1024)} KB`
}
