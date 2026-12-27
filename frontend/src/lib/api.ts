import { API_BASE_URL } from '@/lib/env'
import type { DocumentResult, DocumentSummary } from '@/lib/types'

const DOCUMENTS_URL = `${API_BASE_URL}/api/documents`

/** A failure whose message can be shown to the user. */
export class ApiError extends Error {}

export function processDocument(file: File): Promise<DocumentResult> {
  const body = new FormData()
  body.append('file', file)
  return request(`${DOCUMENTS_URL}/process`, { method: 'POST', body })
}

export function listDocuments(): Promise<DocumentSummary[]> {
  return request(DOCUMENTS_URL)
}

export function getDocument(id: string): Promise<DocumentResult> {
  return request(`${DOCUMENTS_URL}/${id}`)
}

export async function deleteDocument(id: string): Promise<void> {
  await request(`${DOCUMENTS_URL}/${id}`, { method: 'DELETE' })
}

export function documentFileUrl(id: string): string {
  return `${DOCUMENTS_URL}/${id}/file`
}

export function errorText(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong.'
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, options)
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running.")
  }

  if (response.status === 204) return undefined as T
  const data: unknown = await response.json().catch(() => null)
  if (!response.ok || data === null) {
    throw new ApiError(errorMessage(data))
  }
  return data as T
}

function errorMessage(data: unknown): string {
  if (typeof data === 'object' && data !== null && 'message' in data) {
    return String(data.message)
  }
  return 'The server returned an unexpected answer.'
}
