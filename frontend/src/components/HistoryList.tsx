import { useEffect, useState } from 'react'

import { DeleteDocumentButton } from '@/components/DeleteDocumentButton'
import { ErrorAlert } from '@/components/ErrorAlert'
import { StatusBadge } from '@/components/StatusBadge'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { deleteDocument, errorText, getDocument, listDocuments } from '@/lib/api'
import { formatDateTime, formatMoney } from '@/lib/format'
import { TYPE_LABELS } from '@/lib/labels'
import type { DocumentResult, DocumentSummary } from '@/lib/types'

type Props = {
  onOpen: (result: DocumentResult) => void
}

export function HistoryList({ onOpen }: Props) {
  const [documents, setDocuments] = useState<DocumentSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let isCurrent = true
    listDocuments().then(
      (loaded) => isCurrent && setDocuments(loaded),
      (reason: unknown) => isCurrent && setError(errorText(reason)),
    )
    return () => {
      isCurrent = false
    }
  }, [attempt])

  function retry() {
    setError(null)
    setAttempt(attempt + 1)
  }

  async function run(id: string, action: () => Promise<void>) {
    setBusyId(id)
    setError(null)
    try {
      await action()
    } catch (reason) {
      setError(errorText(reason))
    } finally {
      setBusyId(null)
    }
  }

  const open = (id: string) => run(id, async () => onOpen(await getDocument(id)))
  const remove = (id: string) =>
    run(id, async () => {
      await deleteDocument(id)
      setDocuments((current) => current?.filter((document) => document.id !== id) ?? null)
    })

  return (
    <section aria-labelledby="history-title" className="space-y-4">
      <h2 id="history-title" className="text-xl font-medium">
        History
      </h2>
      <p className="text-sm text-muted-foreground">
        This is a demo, so the history starts empty every day.
      </p>

      {error && <ErrorAlert message={error} />}

      {documents === null &&
        (error ? (
          <Button variant="outline" onClick={retry}>
            Try again
          </Button>
        ) : (
          <p role="status" className="flex items-center gap-2 text-muted-foreground">
            <Spinner aria-hidden />
            Loading. This can take a minute if the database was asleep.
          </p>
        ))}

      {documents?.length === 0 && (
        <p className="text-muted-foreground">Nothing here yet. Processed documents are saved here.</p>
      )}

      {documents && documents.length > 0 && (
        <ul className="divide-y rounded-xl border">
          {documents.map((document) => (
            <li key={document.id} className="flex flex-wrap items-center gap-x-4 gap-y-3 p-4">
              <div className="min-w-0 flex-1 basis-64 space-y-1">
                <p className="truncate font-medium" title={document.file_name}>
                  {document.file_name}
                </p>
                <p className="text-sm text-muted-foreground">{describe(document)}</p>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="secondary">{TYPE_LABELS[document.document_type]}</Badge>
                  {document.document_type !== 'other' && <StatusBadge status={document.status} />}
                  {document.is_duplicate && <Badge variant="destructive">Duplicate</Badge>}
                  {document.failed_checks > 0 && (
                    <Badge variant="destructive">
                      {document.failed_checks} {document.failed_checks === 1 ? 'error' : 'errors'}
                    </Badge>
                  )}
                </div>
              </div>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  disabled={busyId !== null}
                  aria-label={`Open ${document.file_name}`}
                  onClick={() => void open(document.id)}
                >
                  {busyId === document.id && <Spinner aria-hidden />}
                  Open
                </Button>
                <DeleteDocumentButton
                  fileName={document.file_name}
                  disabled={busyId !== null}
                  onConfirm={() => void remove(document.id)}
                />
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function describe(document: DocumentSummary): string {
  return [
    document.supplier_name,
    document.total && formatMoney(document.total, document.currency),
    formatDateTime(document.processed_at),
  ]
    .filter(Boolean)
    .join(' · ')
}
