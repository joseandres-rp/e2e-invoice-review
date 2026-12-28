const LOCALE = 'en-GB'

export function formatMoney(amount: string, currency: string | null): string {
  // Intl throws on anything that is not a three-letter currency code.
  if (currency === null || !/^[A-Z]{3}$/.test(currency)) return amount
  return new Intl.NumberFormat(LOCALE, { style: 'currency', currency }).format(Number(amount))
}

/** Write a decimal like 125.0 with two decimals. Other text stays the same. */
export function padAmount(value: string): string {
  return /^-?\d+(\.\d?)?$/.test(value) ? Number(value).toFixed(2) : value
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
