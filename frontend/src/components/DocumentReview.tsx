import { useEffect, useRef, useState, type ReactNode } from 'react'

import { CheckList } from '@/components/CheckList'
import { ErrorAlert } from '@/components/ErrorAlert'
import { ReviewDecision } from '@/components/ReviewDecision'
import { ReviewForm, type Draft } from '@/components/ReviewForm'
import { StatusBadge } from '@/components/StatusBadge'
import { Badge } from '@/components/ui/badge'
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  approveDocument,
  errorText,
  listLedgerAccounts,
  rejectDocument,
  reopenDocument,
  saveReview,
} from '@/lib/api'
import { padAmount } from '@/lib/format'
import { AMOUNT_FIELDS, TYPE_LABELS } from '@/lib/labels'
import type { DocumentResult, LedgerAccount, ReviewFields } from '@/lib/types'

type Props = {
  result: DocumentResult
  onUnsavedChange: (hasChanges: boolean) => void
}

export function DocumentReview({ result: initialResult, onUnsavedChange }: Props) {
  const [result, setResult] = useState(initialResult)
  const [draft, setDraft] = useState(() => toDraft(initialResult))
  const [accounts, setAccounts] = useState<LedgerAccount[]>([])
  const [isBusy, setIsBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const cardRef = useRef<HTMLDivElement>(null)

  const saved = toDraft(result)
  const hasChanges = (Object.keys(draft) as (keyof Draft)[]).some(
    (name) => draft[name] !== saved[name],
  )

  // The button that had focus is gone, so move keyboard and screen reader users to the result.
  useEffect(() => cardRef.current?.focus(), [])

  useEffect(() => {
    listLedgerAccounts().then(setAccounts, (reason: unknown) => setError(errorText(reason)))
  }, [])

  useEffect(() => {
    onUnsavedChange(hasChanges)
    return () => onUnsavedChange(false)
  }, [hasChanges, onUnsavedChange])

  async function run(action: () => Promise<DocumentResult>) {
    setIsBusy(true)
    setError(null)
    try {
      const updated = await action()
      setResult(updated)
      setDraft(toDraft(updated))
      // The button that was used may be gone now.
      cardRef.current?.focus({ preventScroll: true })
    } catch (reason) {
      setError(errorText(reason))
    } finally {
      setIsBusy(false)
    }
  }

  const { classification, checks, fields, id } = result

  return (
    <Card ref={cardRef} tabIndex={-1} aria-label="Review" role="region" className="outline-none">
      <CardHeader>
        <CardTitle className="break-all">{result.file_name}</CardTitle>
        <CardDescription>{classification.reason}</CardDescription>
        <CardAction className="flex flex-wrap justify-end gap-2">
          <Badge variant="secondary">{TYPE_LABELS[classification.document_type]}</Badge>
          {fields && <StatusBadge status={result.status} />}
        </CardAction>
      </CardHeader>

      <CardContent className="space-y-6">
        {fields ? (
          <>
            <Section title="Checks">
              <CheckList checks={checks} />
            </Section>
            <Section title="Details">
              <ReviewForm
                result={result}
                accounts={accounts}
                draft={draft}
                isReadOnly={isBusy || result.status !== 'pending'}
                onChange={(name, value) => setDraft({ ...draft, [name]: value })}
              />
            </Section>
          </>
        ) : (
          <p>This is not an invoice or a receipt, so nothing was extracted.</p>
        )}
        {error && <ErrorAlert message={error} />}
      </CardContent>

      {fields && (
        <CardFooter>
          <ReviewDecision
            result={result}
            hasChanges={hasChanges}
            isBusy={isBusy}
            onSave={() => void run(() => saveReview(id, toFields(draft), draft.ledger_account))}
            onApprove={() => void run(() => approveDocument(id))}
            onReject={(reason) => void run(() => rejectDocument(id, reason))}
            onReopen={() => void run(() => reopenDocument(id))}
          />
        </CardFooter>
      )}
    </Card>
  )
}

function toDraft(result: DocumentResult): Draft {
  const entries = Object.entries(result.fields ?? {}).map(([name, value]) => [
    name,
    AMOUNT_FIELDS.has(name) ? padAmount(value ?? '') : (value ?? ''),
  ])
  return { ...Object.fromEntries(entries), ledger_account: result.ledger_account ?? '' } as Draft
}

function toFields(draft: Draft): ReviewFields {
  const entries = Object.entries(draft)
    .filter(([name]) => name !== 'ledger_account')
    .map(([name, value]) => [name, value.trim() || null])
  return Object.fromEntries(entries) as ReviewFields
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-3 border-t pt-4 first:border-0 first:pt-0">
      <h2 className="font-medium">{title}</h2>
      {children}
    </section>
  )
}
