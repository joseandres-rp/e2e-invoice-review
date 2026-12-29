import { API_BASE_URL } from '@/lib/env'
import type { Sample } from '@/lib/samples'
import type {
  CorrectionEmail,
  DocumentResult,
  DocumentSummary,
  Language,
  LedgerAccount,
  ProcessingEvent,
  ReviewFields,
} from '@/lib/types'

const DOCUMENTS_URL = `${API_BASE_URL}/api/documents`

/** A failure whose message can be shown to the user. */
export class ApiError extends Error {}

/** `ErrorAlert` adds a link to sign in when it shows this message. */
export const SIGN_IN_EXPIRED =
  'Your sign-in has expired. Sign in again, then come back here and try again.'

/** Process a file. The server sends one JSON object per line, so each step is reported live. */
export async function processDocument(
  file: File,
  onEvent: (event: ProcessingEvent) => void,
): Promise<DocumentResult> {
  const body = new FormData()
  body.append('file', file)
  const response = await send(`${DOCUMENTS_URL}/process`, { method: 'POST', body })

  try {
    for await (const line of readLines(response)) {
      const event = JSON.parse(line) as ProcessingEvent
      if (event.event === 'done') return event.document
      if (event.event === 'error') throw new ApiError(event.message)
      onEvent(event)
    }
  } catch (error) {
    if (error instanceof ApiError) throw error
  }
  throw new ApiError('The connection was lost while processing. Try again.')
}

/** Download a sample, so it can be processed like a file the user chose. */
export async function loadSample(sample: Sample, signal: AbortSignal): Promise<File> {
  const response = await send(sample.url, { signal })
  const content = await response.blob()
  return new File([content], sample.fileName, { type: content.type })
}

export function listDocuments(): Promise<DocumentSummary[]> {
  return request(DOCUMENTS_URL)
}

export function getDocument(id: string): Promise<DocumentResult> {
  return request(`${DOCUMENTS_URL}/${id}`)
}

export function saveReview(
  id: string,
  fields: ReviewFields,
  ledgerAccount: string,
): Promise<DocumentResult> {
  return request(
    `${DOCUMENTS_URL}/${id}/review`,
    json('PUT', { fields, ledger_account: ledgerAccount }),
  )
}

export function approveDocument(id: string): Promise<DocumentResult> {
  return request(`${DOCUMENTS_URL}/${id}/approve`, { method: 'POST' })
}

export function rejectDocument(id: string, reason: string): Promise<DocumentResult> {
  return request(`${DOCUMENTS_URL}/${id}/reject`, json('POST', { reason }))
}

export function reopenDocument(id: string): Promise<DocumentResult> {
  return request(`${DOCUMENTS_URL}/${id}/reopen`, { method: 'POST' })
}

/** Write an email that asks the supplier for a corrected invoice. Nothing is sent. */
export function draftCorrectionEmail(
  id: string,
  language: Language,
  signal: AbortSignal,
): Promise<CorrectionEmail> {
  return request(`${DOCUMENTS_URL}/${id}/correction-email`, {
    ...json('POST', { language }),
    signal,
  })
}

export async function deleteDocument(id: string): Promise<void> {
  await send(`${DOCUMENTS_URL}/${id}`, { method: 'DELETE' })
}

export function listLedgerAccounts(): Promise<LedgerAccount[]> {
  return request(`${API_BASE_URL}/api/ledger-accounts`)
}

export function documentFileUrl(id: string): string {
  return `${DOCUMENTS_URL}/${id}/file`
}

export function errorText(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong.'
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await send(url, options)
  const data: unknown = await response.json().catch(() => null)
  if (data === null) throw new ApiError(errorMessage(data))
  return data as T
}

/** Send a request, and turn every failure into a message for the user. */
async function send(url: string, options?: RequestInit): Promise<Response> {
  let response: Response
  try {
    // The API never redirects, so a redirect leads to the sign-in page.
    response = await fetch(url, { ...options, redirect: 'manual' })
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running.")
  }
  if (response.type === 'opaqueredirect' || response.status === 401) {
    throw new ApiError(SIGN_IN_EXPIRED)
  }
  if (!response.ok) throw new ApiError(errorMessage(await response.json().catch(() => null)))
  return response
}

function json(method: string, body: unknown): RequestInit {
  return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

async function* readLines(response: Response): AsyncGenerator<string> {
  if (!response.body) return
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) return
    const lines = (buffer + value).split('\n')
    buffer = lines.pop() ?? ''
    yield* lines
  }
}

function errorMessage(data: unknown): string {
  if (typeof data === 'object' && data !== null && 'message' in data) {
    return String(data.message)
  }
  return 'The server returned an unexpected answer.'
}
