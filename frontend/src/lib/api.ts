import { API_BASE_URL } from '@/lib/env'
import type { DocumentResult } from '@/lib/types'

/** A failure whose message can be shown to the user. */
export class ApiError extends Error {}

export async function processDocument(file: File): Promise<DocumentResult> {
  const body = new FormData()
  body.append('file', file)

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}/api/documents/process`, { method: 'POST', body })
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running.")
  }

  const data: unknown = await response.json().catch(() => null)
  if (!response.ok || data === null) {
    throw new ApiError(errorMessage(data))
  }
  return data as DocumentResult
}

function errorMessage(data: unknown): string {
  if (typeof data === 'object' && data !== null && 'message' in data) {
    return String(data.message)
  }
  return 'The server returned an unexpected answer.'
}
