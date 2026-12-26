import { useEffect, useRef, type ReactNode } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { formatDate, formatMoney } from '@/lib/format'
import type { CheckStatus, DocumentResult, DocumentType, FinancialDocument } from '@/lib/types'

const TYPE_LABELS: Record<DocumentType, string> = {
  invoice: 'Invoice',
  receipt: 'Receipt',
  other: 'Not supported',
}

const CHECK_LABELS: Record<string, string> = {
  vendor_vat_id: 'Supplier VAT ID',
  customer_vat_id: 'Customer VAT ID',
  invoice_total: 'Invoice total',
  receipt_total: 'Receipt total',
}

const STATUS_BADGES: Record<
  CheckStatus,
  { label: string; variant: 'secondary' | 'destructive' | 'outline' }
> = {
  passed: { label: 'Passed', variant: 'secondary' },
  failed: { label: 'Failed', variant: 'destructive' },
  not_checked: { label: 'Not checked', variant: 'outline' },
}

type Props = {
  result: DocumentResult
  onReset: () => void
}

export function ResultSummary({ result, onReset }: Props) {
  const { classification, document, checks, ledger } = result
  const cardRef = useRef<HTMLDivElement>(null)

  // The button that had focus is gone, so move keyboard and screen reader users to the result.
  useEffect(() => cardRef.current?.focus(), [])

  return (
    <Card ref={cardRef} tabIndex={-1} aria-label="Result" role="region" className="outline-none">
      <CardHeader>
        <CardTitle className="break-all">{result.file_name}</CardTitle>
        <CardDescription>{classification.reason}</CardDescription>
        <CardAction>
          <Badge>{TYPE_LABELS[classification.document_type]}</Badge>
        </CardAction>
      </CardHeader>

      <CardContent className="space-y-6">
        {document ? (
          <DocumentFields document={document} />
        ) : (
          <p>This is not an invoice or a receipt, so nothing was extracted.</p>
        )}

        {checks.length > 0 && (
          <Section title="Checks">
            <ul className="space-y-3">
              {checks.map((check) => (
                <li key={check.name} className="flex items-start justify-between gap-4">
                  <div>
                    <p className="font-medium">{CHECK_LABELS[check.name] ?? check.name}</p>
                    <p className="text-muted-foreground">{check.message}</p>
                  </div>
                  <Badge variant={STATUS_BADGES[check.status].variant}>
                    {STATUS_BADGES[check.status].label}
                  </Badge>
                </li>
              ))}
            </ul>
          </Section>
        )}

        {ledger && (
          <Section title="Suggested ledger account">
            <p className="font-medium">
              {ledger.account} {ledger.account_name}
            </p>
            <p className="text-muted-foreground">{ledger.reason}</p>
          </Section>
        )}
      </CardContent>

      <CardFooter>
        <Button size="lg" onClick={onReset}>
          Process another file
        </Button>
      </CardFooter>
    </Card>
  )
}

function DocumentFields({ document }: { document: FinancialDocument }) {
  const fields = [
    ['Supplier', document.supplier.name],
    // Receipts have no invoice number, so a missing one is not worth reporting.
    ...(document.document_type === 'invoice' ? [['Number', document.document_number]] : []),
    ['Date', document.issue_date && formatDate(document.issue_date)],
    ['Total', document.total && formatMoney(document.total, document.currency)],
  ]
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
      {fields.map(([label, value]) => (
        <div key={label} className="contents">
          <dt className="text-muted-foreground">{label}</dt>
          <dd className="font-medium">{value ?? 'Not found'}</dd>
        </div>
      ))}
    </dl>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-3 border-t pt-4">
      <h2 className="font-medium">{title}</h2>
      {children}
    </section>
  )
}
