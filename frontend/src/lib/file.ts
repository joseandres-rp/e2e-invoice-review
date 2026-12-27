const MAX_BYTES = 4 * 1024 * 1024
const ACCEPTED_TYPES = ['application/pdf', 'image/png', 'image/jpeg']

export const ACCEPT = ACCEPTED_TYPES.join(',')

export function isImage(fileName: string): boolean {
  return /\.(png|jpe?g)$/i.test(fileName)
}

/** Explain why a file cannot be sent, or return null. The backend checks again. */
export function fileProblem(file: File): string | null {
  if (!ACCEPTED_TYPES.includes(file.type)) return 'Choose a PDF, PNG, or JPEG file.'
  if (file.size === 0) return 'This file is empty.'
  if (file.size > MAX_BYTES) return 'This file is larger than 4 MB.'
  return null
}
