import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { padAmount } from '@/lib/format'
import { AMOUNT_FIELDS, INVOICE_FIELDS, RECEIPT_FIELDS } from '@/lib/labels'
import type { DocumentResult, FieldName, LedgerAccount, ReviewFields } from '@/lib/types'

/** What is typed in the form. Empty text means the value is missing. */
export type Draft = Record<FieldName, string> & { ledger_account: string }

type Props = {
  result: DocumentResult
  accounts: LedgerAccount[]
  draft: Draft
  isReadOnly: boolean
  onChange: (name: keyof Draft, value: string) => void
}

export function ReviewForm({ result, accounts, draft, isReadOnly, onChange }: Props) {
  const isInvoice = result.classification.document_type === 'invoice'
  const suggestion = result.ledger
  const category = result.document?.expense_category

  return (
    <fieldset disabled={isReadOnly} className="min-w-0 space-y-4">
      <legend className="sr-only">Details</legend>
      <div className="grid gap-4 sm:grid-cols-2">
        {(isInvoice ? INVOICE_FIELDS : RECEIPT_FIELDS).map(({ name, label, type }) => (
          <div key={name} className="min-w-0 space-y-1.5">
            <Label htmlFor={name}>{label}</Label>
            <Input
              id={name}
              type={type ?? 'text'}
              step={type === 'number' ? '0.01' : undefined}
              maxLength={name === 'currency' ? 3 : undefined}
              value={draft[name]}
              aria-describedby={`${name}-note`}
              onChange={(event) =>
                onChange(
                  name,
                  name === 'currency' ? event.target.value.toUpperCase() : event.target.value,
                )
              }
            />
            <p
              id={`${name}-note`}
              className="text-xs text-muted-foreground wrap-anywhere empty:hidden"
            >
              {noteFor(result, name)}
            </p>
            {!isReadOnly &&
              result.conflicts.includes(name) &&
              draft[name] !== readValue(result.second_reading, name) && (
                <Button
                  size="xs"
                  variant="outline"
                  aria-label={`Use this value for ${label}`}
                  onClick={() => {
                    onChange(name, readValue(result.second_reading, name))
                    // The button disappears, so keep keyboard users at this field.
                    document.getElementById(name)?.focus()
                  }}
                >
                  Use this value
                </Button>
              )}
          </div>
        ))}
        {category && (
          <div className="space-y-1.5">
            <p className="text-sm font-medium">Expense category</p>
            <p className="text-muted-foreground">{category}</p>
          </div>
        )}
      </div>

      <div className="space-y-1.5">
        <Label htmlFor="ledger_account">Ledger account</Label>
        <NativeSelect
          id="ledger_account"
          className="w-full"
          value={draft.ledger_account}
          onChange={(event) => onChange('ledger_account', event.target.value)}
        >
          {accounts.map((account) => (
            <NativeSelectOption key={account.code} value={account.code}>
              {account.code} {account.name}
            </NativeSelectOption>
          ))}
        </NativeSelect>
        {suggestion && (
          <p className="text-xs text-muted-foreground">
            AI suggestion: {suggestion.account} {suggestion.account_name}. {suggestion.reason}
          </p>
        )}
      </div>
    </fieldset>
  )
}

/** Say where a value came from, unless Document Intelligence simply read it. */
function noteFor(result: DocumentResult, name: FieldName): string | null {
  if (result.corrected_fields.includes(name)) {
    return `Corrected. Originally read: ${readValue(result.original_fields, name) || 'nothing'}`
  }
  if (result.filled_fields.includes(name)) {
    return 'Read by the second AI. Document Intelligence found nothing.'
  }
  if (result.conflicts.includes(name)) {
    return `The second AI read: ${readValue(result.second_reading, name)}`
  }
  return null
}

function readValue(fields: ReviewFields | null, name: FieldName): string {
  const value = fields?.[name] ?? ''
  return AMOUNT_FIELDS.has(name) ? padAmount(value) : value
}
