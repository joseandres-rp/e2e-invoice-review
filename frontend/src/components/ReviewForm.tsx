import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { padAmount } from '@/lib/format'
import { AMOUNT_FIELDS, INVOICE_FIELDS, RECEIPT_FIELDS } from '@/lib/labels'
import type { DocumentResult, FieldName, LedgerAccount } from '@/lib/types'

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
              aria-describedby={isCorrected(result, name) ? `${name}-original` : undefined}
              onChange={(event) =>
                onChange(
                  name,
                  name === 'currency' ? event.target.value.toUpperCase() : event.target.value,
                )
              }
            />
            {isCorrected(result, name) && (
              <p id={`${name}-original`} className="text-xs text-muted-foreground wrap-anywhere">
                Corrected. Originally read: {originalText(result, name)}
              </p>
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

function originalText(result: DocumentResult, name: FieldName): string {
  const value = result.original_fields?.[name] ?? 'nothing'
  return AMOUNT_FIELDS.has(name) ? padAmount(value) : value
}

function isCorrected(result: DocumentResult, name: FieldName): boolean {
  return result.corrected_fields.includes(name)
}
