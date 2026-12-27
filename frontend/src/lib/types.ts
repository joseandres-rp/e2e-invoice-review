/** The parts of the API's responses this app uses. Amounts are decimal strings. */
export type DocumentType = 'invoice' | 'receipt' | 'other'

export type CheckStatus = 'passed' | 'failed' | 'not_checked'

export type ValidationCheck = {
  name: string
  status: CheckStatus
  message: string
}

export type FinancialDocument = {
  document_type: DocumentType
  supplier: { name: string | null }
  document_number: string | null
  issue_date: string | null
  currency: string | null
  total: string | null
}

export type DocumentResult = {
  id: string
  file_name: string
  classification: { document_type: DocumentType; reason: string }
  document: FinancialDocument | null
  checks: ValidationCheck[]
  ledger: { account: string; account_name: string; reason: string } | null
}

/** One line of the history. */
export type DocumentSummary = {
  id: string
  processed_at: string
  file_name: string
  document_type: DocumentType
  supplier_name: string | null
  currency: string | null
  total: string | null
  failed_checks: number
}
